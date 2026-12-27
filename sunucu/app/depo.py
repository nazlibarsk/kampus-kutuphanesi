"""Kitap, nüsha ve ödünç kayıtları için SQLAlchemy tabanlı depo (veri erişim katmanı).

Kural: `..._getir`/`..._listele` bulamazsa None/boş liste döner (404'ü rota üretir).
Kayıt değiştiren metotlar hata durumunda burada HTTPException fırlatır
(ödev §1.7 `odunc_ver` örneğindeki gibi).
"""

import random
from datetime import date, datetime, timedelta
from typing import NamedTuple

from fastapi import HTTPException
from sqlalchemy import String, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modeller import (
    AyinOkurlari,
    AylikHedef,
    IadeSonucu,
    Kitap,
    KitapDetay,
    KitapListeOgesi,
    KitapOlustur,
    Nusha,
    NushaGuncelle,
    NushaIslemSonucu,
    NushaOlustur,
    Odunc,
    OduncOlustur,
    OkumaOzeti,
    OkurLigi,
    OkurLigiSatiri,
    Profil,
    ProfilGuncelle,
    Rezervasyon,
    RezervasyonOlustur,
    Rozet,
    SifreDegistir,
)
from app.arama import sade_metin
from app.guvenlik import sifre_cok_uzun_mu, sifre_dogrula, sifre_ozetle
from app.okur_ligi import (
    AY_ADLARI,
    ILK_KAC,
    LISTEDE_KAC,
    OduncOzeti,
    OkurSayisi,
    ay_basi,
    ay_metni,
    ay_sayimi,
    gorunen_ad,
    onceki_ay_basi,
    sonraki_ay_basi,
    turkiye_simdi,
)
from app.orm_modeller import KitapDB, KullaniciDB, NushaDB, OduncDB, RezervasyonDB
from app.rozetler import RozetOduncu, rozet_sayimi

ODUNC_SURESI_GUN = 14  # Z3
EN_FAZLA_AKTIF_ODUNC = 3  # Z5
# Z6 "ikinci aktif rezervasyon" der: sırada bekleyen (bekliyor) da nüshası ayrılmış olan (hazir) da aktiftir.
AKTIF_REZERVASYON_DURUMLARI = ("bekliyor", "hazir")


class HazirOlan(NamedTuple):
    """Bu istekte `hazir`'a geçen bir rezervasyon: canlı bildirim (E1) kime ve hangi kitap için gidecek."""

    kullanici_id: int
    rezervasyon_id: int
    kitap_baslik: str


class Depo:
    """Kayıtları bir SQLAlchemy `Session`'ı üzerinden yönetir."""

    def __init__(self, db: Session) -> None:
        self.db = db
        # Bu istekte sıradakine ayrılan rezervasyonlar. Rota, işlem commit'le bittikten SONRA
        # bunları WebSocket'le bildirir; hata çıkarsa rota hiç bildirmez (Depo her istekte yenidir).
        self.yeni_hazirlar: list[HazirOlan] = []

    # -- Kitap ---------------------------------------------------------------

    def kitap_listele(
        self,
        sayfa: int = 1,
        boyut: int = 20,
        kategori: str | None = None,
        q: str | None = None,
    ) -> list[KitapListeOgesi]:
        stmt = select(KitapDB).order_by(KitapDB.id)
        if kategori is not None:
            stmt = stmt.where(KitapDB.kategori == kategori)
        # E4 metin araması: başındaki/sonundaki boşluk silinir, boş q bütün listeyi getirir.
        # Ödevin istediği baslik/yazar .contains() (SQL LIKE) + Türkçe harf için sade metin
        # (SQLite'taki sade() fonksiyonu, veritabani.py). autoescape=True: yazılan % ve _ joker
        # değil düz karakter sayılır. Değerler parametre olarak gider (SQL'e metin birleştirilmez).
        aranan = q.strip() if q else ""
        if aranan:
            sade_kitap = func.sade(KitapDB.baslik + " " + KitapDB.yazar, type_=String)
            stmt = stmt.where(
                or_(
                    KitapDB.baslik.contains(aranan, autoescape=True),
                    KitapDB.yazar.contains(aranan, autoescape=True),
                    sade_kitap.contains(sade_metin(aranan), autoescape=True),
                )
            )
        stmt = stmt.limit(boyut).offset((sayfa - 1) * boyut)
        kitaplar_db = self.db.execute(stmt).scalars().all()

        # Bu sayfadaki kitapların nüsha sayıları tek sorguda: (kitap_id, durum) başına adet.
        kimlikler = [k.id for k in kitaplar_db]
        sayim_stmt = (
            select(NushaDB.kitap_id, NushaDB.durum, func.count())
            .where(NushaDB.kitap_id.in_(kimlikler))
            .group_by(NushaDB.kitap_id, NushaDB.durum)
        )
        toplam: dict[int, int] = {}
        rafta: dict[int, int] = {}
        for kitap_id, durum, adet in self.db.execute(sayim_stmt).all():
            toplam[kitap_id] = toplam.get(kitap_id, 0) + adet
            if durum == "rafta":
                rafta[kitap_id] = adet
        # Rafta ama sıradakine ayrılmış (hazır rezervasyonlu) nüshalar boşta sayılmaz.
        # Ayrılan nüsha her zaman raftadır (alınınca tamamlandi, kaybolunca bekliyor'a döner).
        ayrilan_stmt = (
            select(RezervasyonDB.kitap_id, func.count())
            .where(RezervasyonDB.kitap_id.in_(kimlikler), RezervasyonDB.durum == "hazir")
            .group_by(RezervasyonDB.kitap_id)
        )
        for kitap_id, adet in self.db.execute(ayrilan_stmt).all():
            rafta[kitap_id] = rafta.get(kitap_id, 0) - adet

        sonuc = []
        for k in kitaplar_db:
            kitap = Kitap.model_validate(k, from_attributes=True)
            sonuc.append(
                KitapListeOgesi(
                    **kitap.model_dump(),
                    nusha_sayisi=toplam.get(k.id, 0),
                    rafta_sayisi=rafta.get(k.id, 0),
                )
            )
        return sonuc

    def kitap_detay_getir(self, kitap_id: int) -> KitapDetay | None:
        """Kitap + nüshaları + rafta sayısı. `raftaSayisi` ORM'de olmadığı için
        KitapDetay burada elle kurulur. Rafta sayısı yalnız BOŞTAKİ (ayrılmamış) nüshalar."""
        kitap_db = self.db.get(KitapDB, kitap_id)
        if kitap_db is None:
            return None
        kitap = Kitap.model_validate(kitap_db, from_attributes=True)
        nushalar = [self._nusha_cevabi(n) for n in kitap_db.nushalar]
        rafta_sayisi = sum(1 for n in nushalar if n.durum == "rafta" and not n.ayrildi)
        return KitapDetay(**kitap.model_dump(), nushalar=nushalar, rafta_sayisi=rafta_sayisi)

    def kitap_oneri_getir(self, kategori: str | None = None, haric: int | None = None) -> KitapDetay | None:
        """"Bugün ne okusam?": rafta, kimseye ayrılmamış nüshası olan kitaplardan rastgele biri.

        Ödünçteki, kayıp ve yalnız ayrılmış nüshası olan kitap gelmez; yakında gelecek kitabın
        nüshası olmadığı için o da gelmez (yine de açıkça dışarıda bırakılır). `haric` son gösterilen
        kitap: tekrar gelmesin; uygun tek kitap oysa yine o döner. Uygun kitap yoksa None (rota 404'e çevirir)."""
        # Boştaki nüsha: rafta ve onu gösteren hazır rezervasyon yok (rafta sayısıyla aynı kural)
        ayrilmis = select(RezervasyonDB.nusha_id).where(
            RezervasyonDB.durum == "hazir", RezervasyonDB.nusha_id.is_not(None)
        )
        bos_nushali_kitaplar = select(NushaDB.kitap_id).where(
            NushaDB.durum == "rafta", NushaDB.id.not_in(ayrilmis)
        )
        stmt = (
            select(KitapDB.id)
            .where(KitapDB.id.in_(bos_nushali_kitaplar), KitapDB.beklenen_tarih.is_(None))
            .order_by(KitapDB.id)
        )
        if kategori is not None:
            stmt = stmt.where(KitapDB.kategori == kategori)
        uygunlar = list(self.db.execute(stmt).scalars().all())
        if not uygunlar:
            return None
        # Son gösterilen tekrar gelmesin; başka seçenek yoksa o kalır
        adaylar = [kitap_id for kitap_id in uygunlar if kitap_id != haric] or uygunlar
        return self.kitap_detay_getir(random.choice(adaylar))

    def kitap_ekle(self, veri: KitapOlustur) -> Kitap:
        alanlar = veri.model_dump()
        alanlar["beklenen_tarih"] = self._beklenen_tarih_denetle(veri.beklenen_tarih, None, False)
        kitap_db = KitapDB(**alanlar)
        self.db.add(kitap_db)
        self._isbn_cakismasini_yakala()
        self.db.refresh(kitap_db)
        return Kitap.model_validate(kitap_db, from_attributes=True)

    def kitap_guncelle(self, kitap_id: int, veri: KitapOlustur) -> Kitap:
        kitap_db = self.db.get(KitapDB, kitap_id)
        if kitap_db is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")
        alanlar = veri.model_dump()
        bekleyen_var = any(
            r.durum in AKTIF_REZERVASYON_DURUMLARI for r in kitap_db.rezervasyonlar
        )
        alanlar["beklenen_tarih"] = self._beklenen_tarih_denetle(
            veri.beklenen_tarih, kitap_db.beklenen_tarih, len(kitap_db.nushalar) > 0, bekleyen_var
        )
        for alan, deger in alanlar.items():
            setattr(kitap_db, alan, deger)
        self._isbn_cakismasini_yakala()
        self.db.refresh(kitap_db)
        return Kitap.model_validate(kitap_db, from_attributes=True)

    @staticmethod
    def _beklenen_tarih_denetle(
        yeni: date | None, eski: str | None, nusha_var: bool, bekleyen_var: bool = False
    ) -> str | None:
        """Beklenen tarihi ISO metne çevirir (saklama biçimi). Boşsa None.
        Nüshası olan kitap "yakında" olamaz (409). Kitabı sırada bekleyen varsa da olamaz (409):
        yoksa sıradakiler "henüz gelmedi" diye kitaba bir daha rezervasyon yapamazdı.
        Yeni ya da değişen tarih bugünden önceyse 422; değişmediyse geçmiş tarih kalabilir
        (tarihi geçmiş kitabın adı düzeltilebilsin)."""
        if yeni is None:
            return None
        metin = yeni.isoformat()
        if nusha_var:
            raise HTTPException(status_code=409, detail="Nüshası olan kitaba beklenen tarih verilemez")
        if bekleyen_var:
            raise HTTPException(
                status_code=409, detail="Bu kitabı sırada bekleyenler var, beklenen tarih verilemez"
            )
        if metin != eski and yeni < date.today():
            raise HTTPException(status_code=422, detail="Beklenen tarih bugünden önce olamaz")
        return metin

    def yakinda_listele(self) -> list[Kitap]:
        """Yakında gelecek kitaplar: beklenen tarihi dolu ve hiç nüshası olmayanlar,
        en yakın tarih üstte. `~KitapDB.nushalar.any()` = "hiç nüshası yok" (SQL NOT EXISTS)."""
        stmt = (
            select(KitapDB)
            .where(KitapDB.beklenen_tarih.is_not(None), ~KitapDB.nushalar.any())
            .order_by(KitapDB.beklenen_tarih, KitapDB.id)
        )
        return [Kitap.model_validate(k, from_attributes=True) for k in self.db.execute(stmt).scalars().all()]

    def kitap_sil(self, kitap_id: int) -> None:
        """Geçmişi olmayan kitabı nüshalarıyla birlikte siler. Kayıt silinmez (Z4):
        aktif ödüncü olan kitap 409; nüshalarından birinin eski ödünç kaydı ya da kitabın
        herhangi bir rezervasyonu (iptal/tamamlandı dahil, nüshası hiç olmasa da) varsa 409.

        Gecikmiş ödünç de `aktif`tir (gecikme ayrı bir durum değil, son iade
        tarihinden hesaplanır); bu yüzden ilk kontrol onu da kapsar."""
        kitap_db = self.db.get(KitapDB, kitap_id)
        if kitap_db is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")
        oduncler = [odunc for nusha in kitap_db.nushalar for odunc in nusha.oduncler]
        if any(odunc.durum == "aktif" for odunc in oduncler):
            raise HTTPException(
                status_code=409, detail="Bu kitabın ödünçteki nüshası var, silinemez"
            )
        if oduncler or kitap_db.rezervasyonlar:
            raise HTTPException(status_code=409, detail="Bu kitabın geçmiş kaydı var, silinemez")
        # Buraya gelen kitabın ödünç ve rezervasyon kaydı yok: cascade yalnız nüshaları siler.
        self.db.delete(kitap_db)
        self.db.commit()

    def _isbn_cakismasini_yakala(self) -> None:
        """commit(); aynı ISBN varsa (UNIQUE ihlali) geri al ve 409 döndür.
        Burada yabancı anahtar hatası çıkamaz: kitabın üst kaydı yoktur."""
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Bu ISBN zaten kayıtlı") from None

    # -- Nüsha ---------------------------------------------------------------

    def nusha_ekle(self, kitap_id: int, veri: NushaOlustur) -> NushaIslemSonucu:
        """Yeni nüsha rafta başlar; kitabı bekleyen varsa sıradaki ilk kişiye ayrılır (aynı commit)."""
        # Kitap ÖNCE kontrol edilir: yoksa 404. Böylece aşağıdaki
        # IntegrityError yalnız barkod çakışması (409) olabilir, FK hatası değil.
        kitap_db = self.db.get(KitapDB, kitap_id)
        if kitap_db is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")
        nusha_db = NushaDB(kitap_id=kitap_id, durum="rafta", **veri.model_dump())
        self.db.add(nusha_db)
        # Yakında beklenen kitap geldi: beklenen tarih AYNI commit'te boşalır, kitap
        # "yakında" listesinden çıkar (barkod çakışırsa rollback ikisini de geri alır).
        kitap_db.beklenen_tarih = None
        # flush: nüsha INSERT'i şimdi gider (kimliği atanır, ayırma için gerekir). Barkod çakışması
        # burada yakalanır; commit aşağıda tek seferde yapılır.
        try:
            self.db.flush()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Bu barkod zaten kayıtlı") from None
        ayrilan = self._siradakine_ayir(nusha_db)
        self.db.commit()
        self.db.refresh(nusha_db)
        return self._nusha_islem_sonucu(nusha_db, ayrilan)

    def nusha_barkodla_getir(self, barkod: str) -> Nusha | None:
        stmt = select(NushaDB).where(NushaDB.barkod == barkod)
        nusha_db = self.db.execute(stmt).scalar_one_or_none()
        if nusha_db is None:
            return None
        return self._nusha_cevabi(nusha_db)

    def nusha_guncelle(self, nusha_id: int, veri: NushaGuncelle) -> NushaIslemSonucu:
        """Nüshanın barkodunu düzeltir ve/veya durumunu `rafta`/`kayip` yapar. Tek commit.

        Barkod her nüshada düzeltilebilir, ödünçteki ve ayrılmış nüshada da: ödünç ve
        rezervasyon kayıtları barkoda değil `nusha_id`'ye bağlı, ikisi de aynen kalır (öğrencinin
        ekranı yeni barkodu gösterir). Başka nüshanın barkodu 409 (UNIQUE); aynı barkod gelirse
        bir şey değişmez.
        Durum: ödünçteki nüshada 409 (barkod da gönderildiyse hiçbir şey değişmez).
        Kayıp: birine ayrılmışsa o rezervasyon `bekliyor`'a döner (sıra yeri aynı), kitabın başka
        boştaki nüshası varsa sıradakine ayrılır; cevapta o öğrenci ve nüshanın barkodu döner.
        Rafa konunca kitabı bekleyen varsa ona ayrılır."""
        if veri.durum is not None:
            nusha_db = self._nusha_bul_odunc_yoksa(nusha_id)
        else:
            nusha_db = self.db.get(NushaDB, nusha_id)
            if nusha_db is None:
                raise HTTPException(status_code=404, detail="Nüsha bulunamadı")
        if veri.barkod is not None and veri.barkod != nusha_db.barkod:
            nusha_db.barkod = veri.barkod
            try:
                self.db.flush()
            except IntegrityError:
                self.db.rollback()
                raise HTTPException(status_code=409, detail="Bu barkod zaten kayıtlı") from None
        ayrilan = None
        if veri.durum == "kayip":
            nusha_db.durum = "kayip"
            self._ayirmayi_geri_al(nusha_db)
            yeni_ayrilanlar = self._bos_nushalari_ayir(nusha_db.kitap, haric=nusha_db)
            ayrilan = yeni_ayrilanlar[0] if yeni_ayrilanlar else None
        elif veri.durum == "rafta":
            nusha_db.durum = "rafta"
            ayrilan = self._siradakine_ayir(nusha_db) or self._hazir_rezervasyon(nusha_db.id)
        self.db.commit()
        self.db.refresh(nusha_db)
        return self._nusha_islem_sonucu(nusha_db, ayrilan)

    def nusha_sil(self, nusha_id: int) -> None:
        """Geçmişi olmayan nüshayı siler. Kayıt silinmez (Z4): ödünçteki nüsha 409; eski ödünç
        kaydı ya da onu gösteren bir rezervasyon (ayrılmış, tamamlanmış ya da iptal) varsa 409,
        nüsha kayıp olarak işaretlenebilir."""
        nusha_db = self._nusha_bul_odunc_yoksa(nusha_id)
        rezervasyon_sayisi = self.db.scalar(
            select(func.count()).select_from(RezervasyonDB).where(
                RezervasyonDB.nusha_id == nusha_db.id
            )
        )
        if nusha_db.oduncler or rezervasyon_sayisi > 0:
            raise HTTPException(
                status_code=409,
                detail="Bu nüshanın geçmiş kaydı var, silinemez. Kayıp olarak işaretleyebilirsin",
            )
        self.db.delete(nusha_db)
        self.db.commit()

    # -- Nüshayı sıradakine ayırma (iade, yeni nüsha, rafa dönüş, hazır iptali) --
    # Bu yardımcılar commit ETMEZ: çağıran işlemin tek commit'ine katılırlar.

    def _hazir_rezervasyon(self, nusha_id: int) -> RezervasyonDB | None:
        """Bu nüshanın ayrıldığı (hazır) rezervasyon; yoksa None. Kısmi UNIQUE indeks gereği en çok bir tane."""
        stmt = select(RezervasyonDB).where(
            RezervasyonDB.nusha_id == nusha_id, RezervasyonDB.durum == "hazir"
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def _siradakine_ayir(self, nusha_db: NushaDB) -> RezervasyonDB | None:
        """Nüsha raftaysa ve kimseye ayrılmamışsa, kitabı bekleyen İLK kişinin rezervasyonu
        `hazir` olur ve nüsha ona ayrılır. Sıra kuralı Takip'tekiyle aynı: önce gelen önde
        (`olusturma_zamani`, eşitse `id`). Ayrılan rezervasyonu döndürür; bekleyen yoksa None."""
        if nusha_db.durum != "rafta" or self._hazir_rezervasyon(nusha_db.id) is not None:
            return None
        stmt = (
            select(RezervasyonDB)
            .where(RezervasyonDB.kitap_id == nusha_db.kitap_id, RezervasyonDB.durum == "bekliyor")
            .order_by(RezervasyonDB.olusturma_zamani, RezervasyonDB.id)
            .limit(1)
        )
        ilk = self.db.execute(stmt).scalar_one_or_none()
        if ilk is not None:
            ilk.durum = "hazir"
            ilk.nusha_id = nusha_db.id
            self.yeni_hazirlar.append(HazirOlan(ilk.kullanici_id, ilk.id, nusha_db.kitap.baslik))
        return ilk

    def _ayirmayi_geri_al(self, nusha_db: NushaDB) -> None:
        """Nüsha kaybolunca ona ayrılan rezervasyon `bekliyor`'a döner.
        Oluşturma zamanı değişmediği için sıradaki yeri aynı kalır."""
        rezervasyon = self._hazir_rezervasyon(nusha_db.id)
        if rezervasyon is not None:
            rezervasyon.durum = "bekliyor"
            rezervasyon.nusha_id = None
            self.db.flush()  # indeks ve sonraki sorgular yeni durumu görsün

    def _bos_nushalari_ayir(self, kitap_db: KitapDB, haric: NushaDB | None = None) -> list[RezervasyonDB]:
        """Kitabın boştaki rafta nüshalarını sırayla bekleyenlere ayırır (geri dönen rezervasyon
        başka bir boş nüsha bulabilsin diye). Yeni ayrılan rezervasyonları döndürür."""
        ayrilanlar = []
        for nusha in kitap_db.nushalar:
            if nusha is not haric:
                ayrilan = self._siradakine_ayir(nusha)
                if ayrilan is not None:
                    self.db.flush()  # sonraki nüsha bu rezervasyonu yeniden seçmesin
                    ayrilanlar.append(ayrilan)
        return ayrilanlar

    def _nusha_cevabi(self, nusha_db: NushaDB) -> Nusha:
        """Herkese açık nüsha cevabı: `ayrildi` hazır rezervasyondan hesaplanır (kime olduğu yok)."""
        nusha = Nusha.model_validate(nusha_db, from_attributes=True)
        nusha.ayrildi = self._hazir_rezervasyon(nusha_db.id) is not None
        return nusha

    def _nusha_islem_sonucu(self, nusha_db: NushaDB, ayrilan: RezervasyonDB | None) -> NushaIslemSonucu:
        """Kütüphanecinin işlem cevabı: bir nüsha birine ayrıldıysa öğrencinin numarası ve o
        nüshanın barkodu (kayıpta bu, kaybolan değil kitabın başka bir nüshasıdır)."""
        nusha = self._nusha_cevabi(nusha_db)
        return NushaIslemSonucu(
            **nusha.model_dump(),
            ayrilan_ogrenci_no=ayrilan.kullanici.kullanici_adi if ayrilan is not None else None,
            ayrilan_barkod=ayrilan.nusha.barkod if ayrilan is not None else None,
        )

    def _nusha_bul_odunc_yoksa(self, nusha_id: int) -> NushaDB:
        """Nüshayı getirir; yoksa 404, aktif (gecikmiş dahil) ödüncü varsa 409 fırlatır."""
        nusha_db = self.db.get(NushaDB, nusha_id)
        if nusha_db is None:
            raise HTTPException(status_code=404, detail="Nüsha bulunamadı")
        if any(odunc.durum == "aktif" for odunc in nusha_db.oduncler):
            raise HTTPException(status_code=409, detail="Nüsha ödünçte, önce iade alınmalı")
        return nusha_db

    # -- Profil --------------------------------------------------------------

    @staticmethod
    def profil_tamam_mi(kullanici: KullaniciDB) -> bool:
        """Altı alan da dolu mu (ad soyad, öğrenci no, fakülte, bölüm, sınıf, e-posta)?
        Boşluk zaten girişte None'a çevrilir; yine de metin boşsa eksik sayılır
        (ör. /docs dışından elle yazılmış veri)."""
        alanlar = (
            kullanici.ad_soyad,
            kullanici.ogrenci_no,
            kullanici.fakulte,
            kullanici.bolum,
            kullanici.sinif,
            kullanici.e_posta,
        )
        return all(alan is not None and alan.strip() != "" for alan in alanlar)

    def _profil_cevabi(self, kullanici: KullaniciDB) -> Profil:
        # Kütüphanecide "profil eksik" kavramı yok (ödünç/rezervasyon kuralı yalnız
        # üyede): `tamam` her zaman True, ön yüz uyarı ve yönlendirme göstermez.
        if kullanici.rol == "kutuphaneci":
            tamam = True
        else:
            tamam = self.profil_tamam_mi(kullanici)
        return Profil(
            ad_soyad=kullanici.ad_soyad,
            ogrenci_no=kullanici.ogrenci_no,
            fakulte=kullanici.fakulte,
            bolum=kullanici.bolum,
            sinif=kullanici.sinif,
            e_posta=kullanici.e_posta,
            tamam=tamam,
            ayin_okuru=self.ayin_okuru(kullanici) if kullanici.rol == "uye" else None,
        )

    def profil_getir(self, kullanici: KullaniciDB) -> Profil:
        return self._profil_cevabi(kullanici)

    def profil_guncelle(self, kullanici: KullaniciDB, veri: ProfilGuncelle) -> Profil:
        """Üyede beş alanı birlikte yazar (boş olan None). Liste ve fakülte-bölüm uyumu
        `ProfilGuncelle`'de denetlendi. Gövdedeki `ogrenci_no` yok sayılır:
        öğrenci numarası kayıtta yazılır ve değiştirilemez.
        Kütüphaneci yalnız ad soyadını değiştirir; öğrenciye ait alanlar ve e-posta
        (personelin e-postası giriş adresidir) yok sayılır, boş kalır.

        Öğrencinin profili bir kez tamamlandıysa bilgiler değiştirilebilir ama boşaltılamaz (409):
        yoksa ayrılmış nüshası olan öğrenci profilini boşaltınca nüsha kimseye verilemezdi."""
        onceden_tamam = kullanici.rol == "uye" and self.profil_tamam_mi(kullanici)
        kullanici.ad_soyad = veri.ad_soyad
        if kullanici.rol == "kutuphaneci":
            self.db.commit()
            self.db.refresh(kullanici)
            return self._profil_cevabi(kullanici)
        kullanici.fakulte = veri.fakulte
        kullanici.bolum = veri.bolum
        kullanici.sinif = veri.sinif
        kullanici.e_posta = veri.e_posta
        if onceden_tamam and not self.profil_tamam_mi(kullanici):
            self.db.rollback()
            raise HTTPException(
                status_code=409,
                detail="Bilgilerini bir kez tamamladın, zorunlu alanları boş bırakamazsın",
            )
        self.db.commit()
        self.db.refresh(kullanici)
        return self._profil_cevabi(kullanici)

    def sifre_degistir(self, kullanici: KullaniciDB, veri: SifreDegistir) -> None:
        """Giriş yapan kişi (üye ya da kütüphaneci) kendi şifresini değiştirir. Yeni şifrenin kuralı kayıttakiyle aynı
        (72 bayttan uzun → 422). Mevcut şifre yanlışsa 400: istek anlaşıldı ama
        verilen bilgi yanlış. 401 değil, çünkü token geçerli; 401 ön yüzde
        "oturum süresi doldu" çıkışı yapardı."""
        if sifre_cok_uzun_mu(veri.yeni_sifre):
            raise HTTPException(status_code=422, detail="Şifre en fazla 72 bayt olabilir")
        if not sifre_dogrula(veri.mevcut_sifre, kullanici.sifre_ozeti):
            raise HTTPException(status_code=400, detail="Mevcut şifre hatalı")
        kullanici.sifre_ozeti = sifre_ozetle(veri.yeni_sifre)
        self.db.commit()

    # -- Okur Ligi -------------------------------------------------------------
    # Hiçbir şey saklanmaz; her istekte ödünç kayıtlarından hesaplanır (kurallar app/okur_ligi.py).
    # Yalnız katılan (siralamada) ve profili tam öğrenciler sayılır; geçen ay da bugünkü
    # katılımcılarla hesaplanır (bilinen eksik: o ay katılıp sonra çıkan görünmez).

    def _katilimcilar(self) -> dict[int, KullaniciDB]:
        stmt = select(KullaniciDB).where(KullaniciDB.rol == "uye", KullaniciDB.siralamada.is_(True))
        return {k.id: k for k in self.db.execute(stmt).scalars().all() if self.profil_tamam_mi(k)}

    def _lig_oduncleri(self, kimlikler: list[int], baslangic: date) -> list[OduncOzeti]:
        """Katılımcıların `baslangic`'tan sonra alınan ödünçleri (kitap kimliği nüshadan)."""
        stmt = (
            select(OduncDB.kullanici_id, NushaDB.kitap_id, OduncDB.alis_tarihi, OduncDB.iade_tarihi)
            .join(NushaDB, OduncDB.nusha_id == NushaDB.id)
            .where(OduncDB.kullanici_id.in_(kimlikler), OduncDB.alis_tarihi >= baslangic.isoformat())
        )
        return [OduncOzeti(*satir) for satir in self.db.execute(stmt).all()]

    @staticmethod
    def _lig_satirlari(sayimlar: list[OkurSayisi], katilimcilar: dict[int, KullaniciDB],
                       ben: KullaniciDB) -> list[OkurLigiSatiri]:
        return [
            OkurLigiSatiri(
                sira=sira,
                ad=gorunen_ad(katilimcilar[sayim.kullanici_id].ad_soyad),
                kitap_sayisi=sayim.kitap_sayisi,
                benim=sayim.kullanici_id == ben.id,
            )
            for sira, sayim in enumerate(sayimlar, start=1)
        ]

    def _iki_ayin_sayimi(self, simdi: datetime) -> tuple[dict[int, KullaniciDB], list[OkurSayisi], list[OkurSayisi]]:
        """Katılımcılar, bu ayın ve geçen ayın sıralı sayımı."""
        bugun = simdi.date()
        bu_ay, gecen_ay = ay_basi(bugun), onceki_ay_basi(bugun)
        katilimcilar = self._katilimcilar()
        oduncler = self._lig_oduncleri(list(katilimcilar), gecen_ay)
        bu_ay_sayimi = ay_sayimi(oduncler, bu_ay, sonraki_ay_basi(bu_ay))
        gecen_ay_sayimi = ay_sayimi(oduncler, gecen_ay, bu_ay)
        return katilimcilar, bu_ay_sayimi, gecen_ay_sayimi

    def ayin_okuru(self, kullanici: KullaniciDB, simdi: datetime | None = None) -> str | None:
        """Geçen ayın ilk 3'ündeyse "Kasım 2026", değilse None (öğrenci kartındaki rozet)."""
        if not kullanici.siralamada:
            return None
        simdi = simdi or turkiye_simdi()
        _, _, gecen_ay_sayimi = self._iki_ayin_sayimi(simdi)
        if any(s.kullanici_id == kullanici.id for s in gecen_ay_sayimi[:ILK_KAC]):
            return ay_metni(onceki_ay_basi(simdi.date()))
        return None

    def okur_ligi(self, kullanici: KullaniciDB, simdi: datetime | None = None) -> OkurLigi:
        """Bu ayın sıralaması (ilk 10 + ilk 10 dışındaysam kendi satırım) ve geçen ayın ilk 3'ü."""
        simdi = simdi or turkiye_simdi()
        bugun = simdi.date()
        katilimcilar, bu_ay_sayimi, gecen_ay_sayimi = self._iki_ayin_sayimi(simdi)
        satirlar = self._lig_satirlari(bu_ay_sayimi, katilimcilar, kullanici)
        benim = next((satir for satir in satirlar if satir.benim), None)

        # İlk 3'e girmek için: 3.'nün sayısını GEÇMEK gerekir (eşitlikte önce ulaşan önde kalır).
        ilk3_icin_gereken = None
        if kullanici.id in katilimcilar and (benim is None or benim.sira > ILK_KAC):
            ucuncu = satirlar[ILK_KAC - 1].kitap_sayisi if len(satirlar) >= ILK_KAC else 0
            ilk3_icin_gereken = ucuncu - (benim.kitap_sayisi if benim else 0) + 1

        gecen_ay = onceki_ay_basi(bugun)
        return OkurLigi(
            ay=AY_ADLARI[bugun.month - 1],
            yil=bugun.year,
            kalan_gun=(sonraki_ay_basi(bugun) - bugun).days - 1,
            katiliyorum=kullanici.siralamada,
            gorunen_adim=gorunen_ad(kullanici.ad_soyad),
            siralama=satirlar[:LISTEDE_KAC],
            benim_satirim=benim if benim is not None and benim.sira > LISTEDE_KAC else None,
            ilk3_icin_gereken=ilk3_icin_gereken,
            gecen_ay=AyinOkurlari(
                ay=AY_ADLARI[gecen_ay.month - 1],
                yil=gecen_ay.year,
                ilk_uc=self._lig_satirlari(gecen_ay_sayimi, katilimcilar, kullanici)[:ILK_KAC],
            ),
        )

    # -- Okuma hedefi ve rozetler (Hesabım) ----------------------------------

    def okuma_ozeti(self, kullanici: KullaniciDB, simdi: datetime | None = None) -> OkumaOzeti:
        """Bu ayın hedefi ve okunan sayısı, dört rozet. Hiçbiri saklanmaz, ödünçlerden hesaplanır.
        Bu ay okunan: Okur Ligi'nin `_lig_oduncleri` + `ay_sayimi`'yla (kural ikinci kez yazılmaz);
        lige katılmayan öğrencide de çalışır (katılım yalnız sıralamaya girmeyi belirler).
        Bu yıl okunan: aynı fonksiyon, aralık 1 Ocak - sonraki 1 Ocak (aynı kitap iki ayda alınsa da 1)."""
        simdi = simdi or turkiye_simdi()
        bugun = simdi.date()
        bu_ay = ay_basi(bugun)
        yil_basi = date(bugun.year, 1, 1)
        # Yılın ödünçleri bir kez okunur; ay da yıl da ay_sayimi'yla sayılır, yalnız aralık farklı.
        oduncler = self._lig_oduncleri([kullanici.id], yil_basi)
        sayim = ay_sayimi(oduncler, bu_ay, sonraki_ay_basi(bu_ay))
        yil_sayimi = ay_sayimi(oduncler, yil_basi, date(bugun.year + 1, 1, 1))

        stmt = (
            select(NushaDB.kitap_id, KitapDB.kategori, OduncDB.alis_tarihi,
                   OduncDB.son_iade_tarihi, OduncDB.iade_tarihi)
            .join(NushaDB, OduncDB.nusha_id == NushaDB.id)
            .join(KitapDB, NushaDB.kitap_id == KitapDB.id)
            .where(OduncDB.kullanici_id == kullanici.id)
        )
        rozetler = rozet_sayimi([RozetOduncu(*satir) for satir in self.db.execute(stmt).all()])
        return OkumaOzeti(
            ay=AY_ADLARI[bugun.month - 1],
            yil=bugun.year,
            kalan_gun=(sonraki_ay_basi(bugun) - bugun).days - 1,
            aylik_hedef=kullanici.aylik_hedef,
            bu_ay_okunan=sayim[0].kitap_sayisi if sayim else 0,
            bu_yil_okunan=yil_sayimi[0].kitap_sayisi if yil_sayimi else 0,
            rozetler=[
                Rozet(kod=r.kod, ad=r.ad, kazanildi=r.kazanildi, sayi=r.sayi, gereken=r.gereken)
                for r in rozetler
            ],
        )

    def aylik_hedef_guncelle(self, kullanici: KullaniciDB, veri: AylikHedef) -> OkumaOzeti:
        """Hedefi koyar, değiştirir ya da (null) kaldırır; cevap güncel özet."""
        kullanici.aylik_hedef = veri.aylik_hedef
        self.db.commit()
        return self.okuma_ozeti(kullanici)

    def okur_ligi_katilim(self, kullanici: KullaniciDB, katiliyor: bool) -> OkurLigi:
        """Sıralamaya katıl ya da çık. Katılmak için profil tam olmalı (ad soyad görünür): değilse 409.
        Çıkmak her zaman serbest."""
        if katiliyor and not self.profil_tamam_mi(kullanici):
            raise HTTPException(status_code=409, detail="Önce Profilim'deki bilgilerini tamamla")
        kullanici.siralamada = katiliyor
        self.db.commit()
        self.db.refresh(kullanici)
        return self.okur_ligi(kullanici)

    # -- Ödünç ---------------------------------------------------------------

    def aktif_odunc_sayisi(self, kullanici_id: int) -> int:
        """Üyenin aktif (gecikmiş dahil) ödünç sayısı (ödev §1.7 ipucu)."""
        stmt = select(func.count()).select_from(OduncDB).where(
            OduncDB.kullanici_id == kullanici_id, OduncDB.durum == "aktif"
        )
        return self.db.scalar(stmt)

    def odunc_ver(self, veri: OduncOlustur) -> Odunc:
        """Bir nüshayı bir üyeye 14 günlüğüne ödünç verir. TEK transaction:

        İlk sorguda BEGIN IMMEDIATE ile yazma kilidi alınır; kontroller
        (nüsha var mı, üye var mı, profili tam mı, nüsha rafta mı, 3 sınırı) ve kayıt aynı
        transaction'dadır, tek commit() ile biter. Kontrol hata fırlatırsa
        hiçbir şey yazılmaz. Önce 404'ler (FK hatası 409'a düşmesin), sonra
        422, en son 409'lar denetlenir.
        """
        nusha = self.db.get(NushaDB, veri.nusha_id)
        if nusha is None:
            raise HTTPException(status_code=404, detail="Nüsha bulunamadı")
        uye = self.db.get(KullaniciDB, veri.kullanici_id)
        if uye is None:
            raise HTTPException(status_code=404, detail="Üye bulunamadı")
        if uye.rol != "uye":
            raise HTTPException(status_code=422, detail="Ödünç yalnız üyeye verilebilir")
        if not self.profil_tamam_mi(uye):
            raise HTTPException(
                status_code=409,
                detail="Üye profilini tamamlamamış, önce Profilim sayfasını doldurmalı",
            )
        if nusha.durum != "rafta":
            raise HTTPException(status_code=409, detail="Nüsha rafta değil")
        # Sıradaki birine ayrılmış nüsha yalnız ONA verilebilir.
        ayrilan = self._hazir_rezervasyon(nusha.id)
        if ayrilan is not None and ayrilan.kullanici_id != uye.id:
            raise HTTPException(
                status_code=409,
                detail=f"Bu nüsha sırada bekleyen {ayrilan.kullanici.kullanici_adi} için ayrıldı",
            )
        if self.aktif_odunc_sayisi(uye.id) >= EN_FAZLA_AKTIF_ODUNC:
            raise HTTPException(status_code=409, detail="Ödünç limiti dolu")

        # Üye bu kitabı rezerve etmişse, kitabı alınca rezervasyonu karşılanmış olur (tamamlandi); aynı
        # commit'te kaydedilir, başka üyelerinkine dokunulmaz. Bu sorgular add()'den
        # ÖNCE çalışmalı: sonra çalışsaydı autoflush ödünç INSERT'ini try DIŞINDA
        # gönderir, kısmi indeksin IntegrityError'ı yakalanmaz, 409 yerine 500 dönerdi.
        for rezervasyon in self._aktif_rezervasyonlar(nusha.kitap_id, uye.id):
            serbest = rezervasyon.nusha if rezervasyon.durum == "hazir" else None
            rezervasyon.durum = "tamamlandi"
            # Üye kendisine ayrılan değil de başka bir boş nüshayı aldıysa, ayrılan nüsha
            # serbest kalır ve sıradaki kişiye geçer.
            if serbest is not None and serbest.id != nusha.id:
                self.db.flush()
                self._siradakine_ayir(serbest)

        simdi = datetime.now()
        nusha.durum = "oduncte"
        odunc_db = OduncDB(
            nusha_id=nusha.id,
            kullanici_id=uye.id,
            alis_tarihi=simdi.isoformat(),
            son_iade_tarihi=(simdi + timedelta(days=ODUNC_SURESI_GUN)).isoformat(),
            iade_tarihi=None,
            durum="aktif",
        )
        self.db.add(odunc_db)
        try:
            self.db.commit()
        except IntegrityError:
            # Son güvence: kısmi UNIQUE indeks (aynı nüshaya ikinci aktif ödünç).
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Nüsha zaten ödünçte") from None
        self.db.refresh(odunc_db)
        return self._odunc_cevabi(odunc_db)

    def iade_al(self, odunc_id: int) -> IadeSonucu:
        """İade: kayıt SİLİNMEZ; durum `iade_edildi`, iade tarihi dolar, nüsha `rafta`ya döner (Z4).
        Kitabı bekleyen varsa nüsha sıradaki ilk kişiye ayrılır (rezervasyonu `hazir`), aynı
        commit'te; cevapta o öğrencinin numarası döner (kütüphaneci nüshayı ayırır)."""
        odunc_db = self.db.get(OduncDB, odunc_id)
        if odunc_db is None:
            raise HTTPException(status_code=404, detail="Ödünç bulunamadı")
        if odunc_db.durum != "aktif":
            raise HTTPException(status_code=409, detail="Bu ödünç zaten iade edilmiş")
        odunc_db.durum = "iade_edildi"
        odunc_db.iade_tarihi = datetime.now().isoformat()
        odunc_db.nusha.durum = "rafta"
        ayrilan = self._siradakine_ayir(odunc_db.nusha)
        self.db.commit()
        self.db.refresh(odunc_db)
        return IadeSonucu(
            **self._odunc_cevabi(odunc_db).model_dump(),
            ayrilan_ogrenci_no=ayrilan.kullanici.kullanici_adi if ayrilan is not None else None,
        )

    def odunc_getir(self, odunc_id: int) -> Odunc | None:
        """Tek ödünç; yoksa None (rota 404'e çevirir)."""
        odunc_db = self.db.get(OduncDB, odunc_id)
        if odunc_db is None:
            return None
        return self._odunc_cevabi(odunc_db)

    def sure_uzat(self, odunc_id: int) -> Odunc:
        """E5 süre uzatma: son iade tarihi 7 gün ileri alınır, yalnız bir kez.

        Varlık (404) ve sahiplik (403) rotada denetlenir (rezervasyon iptali gibi).
        Burada iş kuralları (hepsi 409, kayıt var ama durumu uzatmaya uygun değil):
        iade edilmiş, zaten uzatılmış, süresi geçmiş (gecikme geriye dönük silinmesin)
        ya da kitabı BAŞKA biri bekliyor (`bekliyor`/`hazir`, ikisi de aktif rezervasyon). Kişinin kendi
        rezervasyonu ödünç alınca `tamamlandi` olduğu için burada sayılmaz.
        Kontrol + değişiklik tek commit'tedir."""
        odunc_db = self.db.get(OduncDB, odunc_id)
        if odunc_db.durum != "aktif":
            raise HTTPException(status_code=409, detail="İade edilmiş ödünç uzatılamaz")
        if odunc_db.uzatildi:
            raise HTTPException(status_code=409, detail="Bu ödünç zaten bir kez uzatıldı")
        if odunc_db.son_iade_tarihi < datetime.now().isoformat():
            raise HTTPException(
                status_code=409,
                detail="Süresi geçmiş ödünç uzatılamaz, kitabı kütüphaneye götür",
            )
        bekleyen = self.db.execute(
            select(func.count()).select_from(RezervasyonDB).where(
                RezervasyonDB.kitap_id == odunc_db.nusha.kitap_id,
                RezervasyonDB.kullanici_id != odunc_db.kullanici_id,
                RezervasyonDB.durum.in_(AKTIF_REZERVASYON_DURUMLARI),
            )
        ).scalar_one()
        if bekleyen > 0:
            raise HTTPException(status_code=409, detail="Bu kitabı bekleyen var, süre uzatılamaz")
        # 7 gün bugünden değil, mevcut son iade tarihinden sayılır (toplam 21 gün).
        eski_son = datetime.fromisoformat(odunc_db.son_iade_tarihi)
        odunc_db.son_iade_tarihi = (eski_son + timedelta(days=7)).isoformat()
        odunc_db.uzatildi = True
        self.db.commit()
        self.db.refresh(odunc_db)
        return self._odunc_cevabi(odunc_db)

    def odunc_listele(
        self, kullanici_id: int | None = None, gecikmis: bool = False
    ) -> list[Odunc]:
        """Ödünçler, en yeni üstte. `kullanici_id` verilirse yalnız o kişinin;
        `gecikmis=True` ise yalnız aktif ve son iade tarihi geçmiş olanlar.
        Tarihler ISO metin olduğu için `<` karşılaştırması zaman sırasıyla aynıdır."""
        stmt = select(OduncDB).order_by(OduncDB.id.desc())
        if kullanici_id is not None:
            stmt = stmt.where(OduncDB.kullanici_id == kullanici_id)
        if gecikmis:
            stmt = stmt.where(
                OduncDB.durum == "aktif",
                OduncDB.son_iade_tarihi < datetime.now().isoformat(),
            )
        oduncler_db = self.db.execute(stmt).scalars().all()
        return [self._odunc_cevabi(o) for o in oduncler_db]

    def _odunc_cevabi(self, odunc_db: OduncDB) -> Odunc:
        """ORM ödünç kaydını cevaba çevirir. Barkod, kitap kimliği/adı ve kullanıcı adı
        ORM'de ödüncün kendi alanı değildir; ilişkilerden doldurulur
        (KitapDetay'daki rafta_sayisi gibi elle kurulur)."""
        return Odunc(
            id=odunc_db.id,
            nusha_id=odunc_db.nusha_id,
            kullanici_id=odunc_db.kullanici_id,
            alis_tarihi=odunc_db.alis_tarihi,
            son_iade_tarihi=odunc_db.son_iade_tarihi,
            iade_tarihi=odunc_db.iade_tarihi,
            durum=odunc_db.durum,
            uzatildi=odunc_db.uzatildi,
            barkod=odunc_db.nusha.barkod,
            kitap_id=odunc_db.nusha.kitap_id,
            kitap_baslik=odunc_db.nusha.kitap.baslik,
            kullanici_adi=odunc_db.kullanici.kullanici_adi,
        )

    # -- Rezervasyon ---------------------------------------------------------

    def _aktif_rezervasyonlar(self, kitap_id: int, kullanici_id: int) -> list[RezervasyonDB]:
        """Bir üyenin bir kitaptaki `bekliyor`/`hazir` rezervasyonları (ödev §1.7 ipucu
        sorgusu; ipucu yalnız `bekliyor`'a bakar, ama Z6 "aktif" der, `hazir` da aktif sayılır).
        Normalde en çok bir tane olur.
        `.in_()` SQL'deki `durum IN ('bekliyor', 'hazir')` karşılığıdır."""
        stmt = select(RezervasyonDB).where(
            RezervasyonDB.kitap_id == kitap_id,
            RezervasyonDB.kullanici_id == kullanici_id,
            RezervasyonDB.durum.in_(AKTIF_REZERVASYON_DURUMLARI),
        )
        return list(self.db.execute(stmt).scalars().all())

    def rezervasyon_ekle(self, veri: RezervasyonOlustur, kullanici_id: int) -> Rezervasyon:
        """Rafta nüshası olmayan kitap için rezervasyon (Z6). Kullanıcı token'dan gelir.

        Kontrol + kayıt tek transaction'dadır (BEGIN IMMEDIATE). Kitap önce kontrol
        edilir (404), sonra üyenin profili (409, ödünçteki profil_tamam_mi), sonra
        rafta nüsha (409), sonra tekillik (409, sorguyla).
        """
        kitap_db = self.db.get(KitapDB, veri.kitap_id)
        if kitap_db is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")
        # Henüz gelmemiş ("yakında") kitap rezerve edilemez: ödev Z6 "rafta nüshası kalmamış"
        # kitap der; hiç gelmemiş kitabın sırası olmaz.
        if kitap_db.beklenen_tarih is not None and not kitap_db.nushalar:
            raise HTTPException(status_code=409, detail="Bu kitap henüz kütüphaneye gelmedi")
        uye = self.db.get(KullaniciDB, kullanici_id)  # token'dan geldiği için vardır
        if uye is None or not self.profil_tamam_mi(uye):
            raise HTTPException(status_code=409, detail="Önce profil bilgilerini tamamlamalısın")
        # Hiç nüshası olmayan ya da hepsi kayıp olan kitap da rezerve edilebilir: Z6 yalnız
        # "rafta nüshası kalmamış" der, tek kontrol budur.
        # Sıradakine ayrılmış nüsha boşta sayılmaz: o varken de başkası sıraya girebilir.
        if any(
            nusha.durum == "rafta" and self._hazir_rezervasyon(nusha.id) is None
            for nusha in kitap_db.nushalar
        ):
            raise HTTPException(
                status_code=409, detail="Bu kitabın rafta nüshası var, rezervasyon gerekmez"
            )
        if self._aktif_rezervasyonlar(kitap_db.id, kullanici_id):
            raise HTTPException(status_code=409, detail="Zaten sıradasın")

        rezervasyon_db = RezervasyonDB(
            kitap_id=kitap_db.id,
            kullanici_id=kullanici_id,
            olusturma_zamani=datetime.now().isoformat(),
            durum="bekliyor",
        )
        self.db.add(rezervasyon_db)
        self.db.commit()
        self.db.refresh(rezervasyon_db)
        return self._rezervasyon_cevabi(rezervasyon_db)

    def rezervasyon_getir(self, rez_id: int) -> Rezervasyon | None:
        rezervasyon_db = self.db.get(RezervasyonDB, rez_id)
        if rezervasyon_db is None:
            return None
        return self._rezervasyon_cevabi(rezervasyon_db)

    def rezervasyon_listele(self, kullanici_id: int) -> list[Rezervasyon]:
        """Bir kullanıcının tüm rezervasyonları (geçmiş dahil), en yeni üstte."""
        stmt = (
            select(RezervasyonDB)
            .where(RezervasyonDB.kullanici_id == kullanici_id)
            .order_by(RezervasyonDB.id.desc())
        )
        return [self._rezervasyon_cevabi(r) for r in self.db.execute(stmt).scalars().all()]

    def aktif_rezervasyonlar_listele(self) -> list[Rezervasyon]:
        """Kütüphaneci için bütün aktif (`bekliyor`/`hazir`) rezervasyonlar, SIRA KURALIYLA:
        önce gelen önde (`olusturma_zamani`, eşitse `id`). Bir kitabı bekleyenlerin ilki
        bu sıradaki ilk kayıttır."""
        stmt = (
            select(RezervasyonDB)
            .where(RezervasyonDB.durum.in_(AKTIF_REZERVASYON_DURUMLARI))
            .order_by(RezervasyonDB.olusturma_zamani, RezervasyonDB.id)
        )
        return [self._rezervasyon_cevabi(r) for r in self.db.execute(stmt).scalars().all()]

    def rezervasyon_iptal_et(self, rez_id: int) -> None:
        """Kayıt SİLİNMEZ, durumu `iptal` olur. Zaten kapanmışsa (iptal/tamamlandi) 409: kayıt var
        ama mevcut durumuyla çakışıyor (tekrar iadede de aynı mantık).
        Varlık (404) ve sahiplik (403) rotada denetlenir (ders kodundaki `bilet_iptal` gibi)."""
        rezervasyon_db = self.db.get(RezervasyonDB, rez_id)
        if rezervasyon_db.durum not in AKTIF_REZERVASYON_DURUMLARI:
            raise HTTPException(status_code=409, detail="Bu rezervasyon zaten kapanmış")
        # Hazır rezervasyon iptal edilirse ayrılan nüsha sıradaki kişiye geçer (aynı commit).
        serbest = rezervasyon_db.nusha if rezervasyon_db.durum == "hazir" else None
        rezervasyon_db.durum = "iptal"
        if serbest is not None:
            self.db.flush()
            self._siradakine_ayir(serbest)
        self.db.commit()

    def _rezervasyon_cevabi(self, rezervasyon_db: RezervasyonDB) -> Rezervasyon:
        """ORM rezervasyonunu cevaba çevirir. Yalnız okunur `kitapBaslik`, `kullaniciAdi` ve `barkod`
        ilişkilerden doldurulur (ekran kitap adını ayrı istek atmadan göstersin diye); girdi aynı kalır."""
        return Rezervasyon(
            id=rezervasyon_db.id,
            kitap_id=rezervasyon_db.kitap_id,
            kullanici_id=rezervasyon_db.kullanici_id,
            olusturma_zamani=rezervasyon_db.olusturma_zamani,
            durum=rezervasyon_db.durum,
            kitap_baslik=rezervasyon_db.kitap.baslik,
            kullanici_adi=rezervasyon_db.kullanici.kullanici_adi,
            # Barkod yalnız hazırken (ayrılan nüsha); tamamlanmış/iptal kayıtta gösterilmez.
            barkod=rezervasyon_db.nusha.barkod
            if rezervasyon_db.durum == "hazir" and rezervasyon_db.nusha is not None
            else None,
        )
