"""Kitap ve nüsha kayıtları için SQLAlchemy tabanlı depo (veri erişim katmanı).

Kural: `..._getir`/`..._listele` bulamazsa None/boş liste döner (404'ü rota üretir).
Kayıt değiştiren metotlar hata durumunda burada HTTPException fırlatır
(ödev §1.7 `odunc_ver` örneğindeki gibi).
"""

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modeller import Kitap, KitapDetay, KitapOlustur, Nusha, NushaGuncelle, NushaOlustur
from app.orm_modeller import KitapDB, NushaDB


class Depo:
    """Kayıtları bir SQLAlchemy `Session`'ı üzerinden yönetir."""

    def __init__(self, db: Session) -> None:
        self.db = db

    # -- Kitap ---------------------------------------------------------------

    def kitap_listele(
        self, sayfa: int = 1, boyut: int = 20, kategori: str | None = None
    ) -> list[Kitap]:
        stmt = select(KitapDB).order_by(KitapDB.id)
        if kategori is not None:
            stmt = stmt.where(KitapDB.kategori == kategori)
        stmt = stmt.limit(boyut).offset((sayfa - 1) * boyut)
        kitaplar_db = self.db.execute(stmt).scalars().all()
        return [Kitap.model_validate(k, from_attributes=True) for k in kitaplar_db]

    def kitap_detay_getir(self, kitap_id: int) -> KitapDetay | None:
        """Kitap + nüshaları + rafta sayısı. `raftaSayisi` ORM'de olmadığı için
        KitapDetay burada elle kurulur."""
        kitap_db = self.db.get(KitapDB, kitap_id)
        if kitap_db is None:
            return None
        kitap = Kitap.model_validate(kitap_db, from_attributes=True)
        nushalar = [Nusha.model_validate(n, from_attributes=True) for n in kitap_db.nushalar]
        rafta_sayisi = sum(1 for n in nushalar if n.durum == "rafta")
        return KitapDetay(**kitap.model_dump(), nushalar=nushalar, rafta_sayisi=rafta_sayisi)

    def kitap_ekle(self, veri: KitapOlustur) -> Kitap:
        kitap_db = KitapDB(**veri.model_dump())
        self.db.add(kitap_db)
        self._isbn_cakismasini_yakala()
        self.db.refresh(kitap_db)
        return Kitap.model_validate(kitap_db, from_attributes=True)

    def kitap_guncelle(self, kitap_id: int, veri: KitapOlustur) -> Kitap:
        kitap_db = self.db.get(KitapDB, kitap_id)
        if kitap_db is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")
        for alan, deger in veri.model_dump().items():
            setattr(kitap_db, alan, deger)
        self._isbn_cakismasini_yakala()
        self.db.refresh(kitap_db)
        return Kitap.model_validate(kitap_db, from_attributes=True)

    def kitap_sil(self, kitap_id: int) -> None:
        """Aktif ödüncü olan kitap silinemez (409). Yoksa cascade ile nüshaları,
        eski ödünç kayıtları ve rezervasyonları da silinir.

        Gecikmiş ödünç de `aktif`tir (gecikme ayrı bir durum değil, son iade
        tarihinden hesaplanır); bu yüzden bu kontrol onu da kapsar."""
        kitap_db = self.db.get(KitapDB, kitap_id)
        if kitap_db is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")
        aktif_odunc_var = any(
            odunc.durum == "aktif" for nusha in kitap_db.nushalar for odunc in nusha.oduncler
        )
        if aktif_odunc_var:
            raise HTTPException(
                status_code=409, detail="Bu kitabın ödünçteki nüshası var, silinemez"
            )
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

    def nusha_ekle(self, kitap_id: int, veri: NushaOlustur) -> Nusha:
        # Kitap commit'ten ÖNCE kontrol edilir: yoksa 404. Böylece aşağıdaki
        # IntegrityError yalnız barkod çakışması (409) olabilir, FK hatası değil.
        if self.db.get(KitapDB, kitap_id) is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")
        nusha_db = NushaDB(kitap_id=kitap_id, durum="rafta", **veri.model_dump())
        self.db.add(nusha_db)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Bu barkod zaten kayıtlı") from None
        self.db.refresh(nusha_db)
        return Nusha.model_validate(nusha_db, from_attributes=True)

    def nusha_barkodla_getir(self, barkod: str) -> Nusha | None:
        stmt = select(NushaDB).where(NushaDB.barkod == barkod)
        nusha_db = self.db.execute(stmt).scalar_one_or_none()
        if nusha_db is None:
            return None
        return Nusha.model_validate(nusha_db, from_attributes=True)

    def nusha_durum_guncelle(self, nusha_id: int, veri: NushaGuncelle) -> Nusha:
        """Nüshayı `rafta` ya da `kayip` yapar. Ödünçteki nüsha elle değiştirilemez (409)."""
        nusha_db = self._nusha_bul_odunc_yoksa(nusha_id)
        nusha_db.durum = veri.durum
        self.db.commit()
        self.db.refresh(nusha_db)
        return Nusha.model_validate(nusha_db, from_attributes=True)

    def nusha_sil(self, nusha_id: int) -> None:
        """Ödünçteki nüsha silinemez (409). Yoksa eski ödünç kayıtlarıyla birlikte silinir."""
        nusha_db = self._nusha_bul_odunc_yoksa(nusha_id)
        self.db.delete(nusha_db)
        self.db.commit()

    def _nusha_bul_odunc_yoksa(self, nusha_id: int) -> NushaDB:
        """Nüshayı getirir; yoksa 404, aktif (gecikmiş dahil) ödüncü varsa 409 fırlatır."""
        nusha_db = self.db.get(NushaDB, nusha_id)
        if nusha_db is None:
            raise HTTPException(status_code=404, detail="Nüsha bulunamadı")
        if any(odunc.durum == "aktif" for odunc in nusha_db.oduncler):
            raise HTTPException(status_code=409, detail="Nüsha ödünçte, önce iade alınmalı")
        return nusha_db
