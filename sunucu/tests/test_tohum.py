"""Tohum betiği testleri: tekrar çalıştırma güvenli ve veri kurallarla tutarlı."""

from datetime import datetime

from sqlalchemy import func, select

from app.depo import EN_FAZLA_AKTIF_ODUNC
from app.orm_modeller import KitapDB, KullaniciDB, NushaDB, OduncDB, RezervasyonDB
from app.tohum import tohum_verisi_ekle


def _sayilar(db):
    """Her tablodaki kayıt sayısı."""
    return [db.execute(select(func.count()).select_from(model)).scalar_one()
            for model in (KullaniciDB, KitapDB, NushaDB, OduncDB, RezervasyonDB)]


def test_tohum_ikinci_calistirmada_bir_sey_eklemez(test_db_session_fabrikasi, capsys):
    with test_db_session_fabrikasi() as db:
        tohum_verisi_ekle(db)
        ilk = _sayilar(db)
        tohum_verisi_ekle(db)          # hata vermemeli
        assert _sayilar(db) == ilk     # hiçbir şey eklenmedi, silinmedi
    assert "ATLANDI" in capsys.readouterr().out


def test_tohum_dolu_veritabanina_dokunmaz(test_db_session_fabrikasi):
    """Önce arayüzden 260001 numarasıyla kayıt olunduysa tohum çakışmadan atlar."""
    with test_db_session_fabrikasi() as db:
        db.add(KullaniciDB(kullanici_adi="260001", sifre_ozeti="x", rol="uye",
                           olusturma_zamani=datetime.now().isoformat()))
        db.commit()
        tohum_verisi_ekle(db)
        assert _sayilar(db) == [1, 0, 0, 0, 0]


def test_tohum_verisi_kurallarla_tutarli(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        tohum_verisi_ekle(db)
        simdi = datetime.now().isoformat()

        # Her rolden en az bir hesap (ödev §7 O9)
        roller = set(db.execute(select(KullaniciDB.rol)).scalars().all())
        assert roller == {"kutuphaneci", "uye"}

        # Öğrenciler öğrenci numarasıyla giriş yapar: kullanıcı adı 6 rakam, 0 ile başlamaz,
        # öğrenci no ile aynı
        for uye in db.execute(select(KullaniciDB).where(KullaniciDB.rol == "uye")).scalars():
            assert uye.kullanici_adi.isdigit() and len(uye.kullanici_adi) == 6
            assert uye.kullanici_adi[0] != "0"
            assert uye.ogrenci_no == uye.kullanici_adi

        # En az 25 kitap: sayfalama görünsün
        assert _sayilar(db)[1] >= 25

        # Hiçbir üye limitte değil (kontrol noktasında bir ödünç daha alabilsin)
        for uye in db.execute(select(KullaniciDB).where(KullaniciDB.rol == "uye")).scalars():
            aktif = [o for o in uye.oduncler if o.durum == "aktif"]
            assert len(aktif) < EN_FAZLA_AKTIF_ODUNC

        # 'oduncte' nüshanın tam bir aktif ödüncü var; diğerlerinin hiç yok
        for nusha in db.execute(select(NushaDB)).scalars():
            aktif = [o for o in nusha.oduncler if o.durum == "aktif"]
            assert len(aktif) == (1 if nusha.durum == "oduncte" else 0)

        # Üç ödünç türü de var
        oduncler = db.execute(select(OduncDB)).scalars().all()
        assert any(o.durum == "aktif" and o.son_iade_tarihi >= simdi for o in oduncler)  # zamanında
        assert any(o.durum == "aktif" and o.son_iade_tarihi < simdi for o in oduncler)   # gecikmiş
        assert any(o.durum == "iade_edildi" and o.iade_tarihi for o in oduncler)         # iade edilmiş

        # Bekleyen rezervasyon var; kontrol noktası için Sapiens rafta yok ve rezervasyonsuz
        rezervasyonlar = db.execute(select(RezervasyonDB)).scalars().all()
        assert sorted(r.durum for r in rezervasyonlar) == ["bekliyor", "hazir"]
        # Bekleyen: 260001, Tutunamayanlar (nüshası ödünçte, ayrılmamış).
        bekleyen = next(r for r in rezervasyonlar if r.durum == "bekliyor")
        assert bekleyen.kullanici.kullanici_adi == "260001"
        assert bekleyen.kitap.baslik == "Tutunamayanlar" and bekleyen.nusha_id is None
        # Hazır, gerçek akışla tutarlı: 260002'ye ayrılan nüsha rafta, aynı kitabın,
        # kimsede değil; ondan önce sırada bekleyen yok (sıradaki ilk kişiydi).
        hazir = next(r for r in rezervasyonlar if r.durum == "hazir")
        assert hazir.kullanici.kullanici_adi == "260002"
        assert hazir.nusha.durum == "rafta" and hazir.nusha.kitap_id == hazir.kitap_id
        assert not any(o.durum == "aktif" for o in hazir.nusha.oduncler)
        assert any(o.durum == "iade_edildi" for o in hazir.nusha.oduncler)  # iadeyle ayrıldı
        sapiens = db.execute(select(KitapDB).where(KitapDB.baslik == "Sapiens")).scalar_one()
        assert all(n.durum != "rafta" for n in sapiens.nushalar)
        assert sapiens.rezervasyonlar == []


def test_tohum_okur_ligi_ornekleri(test_db_session_fabrikasi):
    """Altı örnek öğrenci ligde; 260001 katılmış, 260002 katılmamış; geçen ayın ilk 3'ü
    (sabit günlerden) Can, Deniz (Zeynep'le eşit ama 4. kitaba önce ulaştı), Zeynep."""
    from app.depo import Depo

    with test_db_session_fabrikasi() as db:
        tohum_verisi_ekle(db)
        kullanicilar = {k.kullanici_adi: k for k in db.execute(select(KullaniciDB)).scalars().all()}
        assert [no for no in kullanicilar if no.startswith("2600")] == [
            "260001", "260002", "260004", "260005", "260006", "260007", "260008", "260009"]
        assert kullanicilar["260001"].siralamada is True
        assert kullanicilar["260002"].siralamada is False
        lig = Depo(db).okur_ligi(kullanicilar["260001"], datetime.now())
        assert [(s.ad, s.kitap_sayisi) for s in lig.gecen_ay.ilk_uc] == [
            ("Can Y.", 5), ("Deniz Ş.", 4), ("Zeynep A.", 4)]
        assert "260002" not in [s.ad for s in lig.siralama] and "Mert A." not in [s.ad for s in lig.siralama]


def test_tohum_okuma_hedefi(test_db_session_fabrikasi):
    """260001'in aylık hedefi 5, 260002'nin hedefi yok; özet uç noktası ikisinde de çalışır."""
    from app.depo import Depo

    with test_db_session_fabrikasi() as db:
        tohum_verisi_ekle(db)
        kullanicilar = {k.kullanici_adi: k for k in db.execute(select(KullaniciDB)).scalars().all()}
        assert kullanicilar["260001"].aylik_hedef == 5
        assert kullanicilar["260002"].aylik_hedef is None
        ozet = Depo(db).okuma_ozeti(kullanicilar["260001"])
        assert ozet.aylik_hedef == 5
        assert len(ozet.rozetler) == 4
