"""Okur Ligi testleri: sayım kuralları, eşitlik, ay sınırı, gizlilik, katılım ve yetki.

Hesap testleri Depo'yu sabit bir "şimdi" ile çağırır (2026-12-20 12:00, Türkiye saati);
böylece sonuç testin çalıştığı güne bağlı kalmaz. Uç nokta testleri TestClient kullanır.
"""

from datetime import datetime, timedelta

from app.depo import Depo
from app.guvenlik import token_uret
from app.okur_ligi import gorunen_ad
from app.orm_modeller import KitapDB, KullaniciDB, NushaDB, OduncDB

SIMDI = datetime(2026, 12, 20, 12, 0)


def _baslik(token):
    return {"Authorization": f"Bearer {token}"}


def _ogrenci(db, no, ad, siralamada=True, profil_tam=True):
    ogrenci = KullaniciDB(
        kullanici_adi=no, sifre_ozeti="x", rol="uye", olusturma_zamani=SIMDI.isoformat(),
        ad_soyad=ad, ogrenci_no=no, siralamada=siralamada,
        fakulte="Mühendislik Fakültesi" if profil_tam else None,
        bolum="Bilgisayar Mühendisliği" if profil_tam else None,
        sinif="1. sınıf" if profil_tam else None,
        e_posta=f"ogrenci{no}@example.com" if profil_tam else None,
    )
    db.add(ogrenci)
    db.flush()
    return ogrenci


def _kitaplar(db, adet):
    """`adet` kitap, her birinin bir nüshası; nüshaları döner."""
    nushalar = []
    for sira in range(1, adet + 1):
        kitap = KitapDB(baslik=f"Kitap {sira}", yazar="Yazar", isbn=f"978-9-{sira:03d}",
                        yayin_yili=2000, kategori="Roman")
        kitap.nushalar = [NushaDB(barkod=f"T{sira:03d}-1", durum="rafta")]
        db.add(kitap)
        nushalar.append(kitap.nushalar[0])
    db.flush()
    return nushalar


def _odunc(db, nusha, ogrenci, alis, iade=None):
    """`alis`/`iade` datetime; iade yoksa aktif ödünç."""
    db.add(OduncDB(nusha=nusha, kullanici=ogrenci, alis_tarihi=alis.isoformat(),
                   son_iade_tarihi=(alis + timedelta(days=14)).isoformat(),
                   iade_tarihi=iade.isoformat() if iade else None,
                   durum="iade_edildi" if iade else "aktif"))


def _gun(gun, saat=10):
    """Aralık 2026'nın bir günü."""
    return datetime(2026, 12, gun, saat, 0)


def _sayilar(lig):
    return [(satir.ad, satir.kitap_sayisi) for satir in lig.siralama]


# --- Sayım ----------------------------------------------------------------------


def test_her_farkli_kitap_bir_sayilir_aktif_odunc_dahil(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        elif_ = _ogrenci(db, "260001", "Elif Kaya")
        n = _kitaplar(db, 3)
        _odunc(db, n[0], elif_, _gun(2), _gun(5))
        _odunc(db, n[1], elif_, _gun(6), _gun(9))
        _odunc(db, n[2], elif_, _gun(10))  # aktif ödünç de sayılır
        db.commit()
        lig = Depo(db).okur_ligi(elif_, SIMDI)
        assert _sayilar(lig) == [("Elif K.", 3)]
        assert lig.siralama[0].benim is True


def test_ayni_kitap_iki_kez_bir_sayilir(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        elif_ = _ogrenci(db, "260001", "Elif Kaya")
        n = _kitaplar(db, 1)
        _odunc(db, n[0], elif_, _gun(2), _gun(5))
        _odunc(db, n[0], elif_, _gun(8), _gun(12))
        db.commit()
        assert _sayilar(Depo(db).okur_ligi(elif_, SIMDI)) == [("Elif K.", 1)]


def test_ayni_gun_iade_sayilmaz(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        elif_ = _ogrenci(db, "260001", "Elif Kaya")
        n = _kitaplar(db, 2)
        _odunc(db, n[0], elif_, _gun(3, 9), _gun(3, 17))  # aynı gün geri verildi
        _odunc(db, n[1], elif_, _gun(4, 23), _gun(5, 1))  # ertesi gün: sayılır
        db.commit()
        assert _sayilar(Depo(db).okur_ligi(elif_, SIMDI)) == [("Elif K.", 1)]


def test_esitlikte_sayiya_once_ulasan_onde(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        elif_ = _ogrenci(db, "260001", "Elif Kaya")
        can = _ogrenci(db, "260005", "Can Yılmaz")
        n = _kitaplar(db, 4)
        # İkisi de 2 kitap; Elif önce başladı ama 2. kitabına Can'dan SONRA ulaştı.
        _odunc(db, n[0], elif_, _gun(1), _gun(2))
        _odunc(db, n[1], elif_, _gun(10), _gun(11))
        _odunc(db, n[2], can, _gun(4), _gun(5))
        _odunc(db, n[3], can, _gun(6), _gun(7))
        db.commit()
        lig = Depo(db).okur_ligi(elif_, SIMDI)
        assert _sayilar(lig) == [("Can Y.", 2), ("Elif K.", 2)]
        assert [satir.sira for satir in lig.siralama] == [1, 2]


def test_ay_siniri(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        elif_ = _ogrenci(db, "260001", "Elif Kaya")
        n = _kitaplar(db, 3)
        _odunc(db, n[0], elif_, datetime(2026, 11, 30, 23, 59), datetime(2026, 12, 3))  # Kasım'da alındı
        _odunc(db, n[1], elif_, datetime(2026, 12, 1, 0, 0), _gun(3))  # Aralık'ın ilk dakikası
        _odunc(db, n[2], elif_, datetime(2026, 10, 15), datetime(2026, 10, 20))  # iki ay önce: hiç sayılmaz
        db.commit()
        lig = Depo(db).okur_ligi(elif_, SIMDI)
        assert (lig.ay, lig.yil) == ("Aralık", 2026)
        assert _sayilar(lig) == [("Elif K.", 1)]
        assert (lig.gecen_ay.ay, lig.gecen_ay.yil) == ("Kasım", 2026)
        assert [(s.ad, s.kitap_sayisi) for s in lig.gecen_ay.ilk_uc] == [("Elif K.", 1)]
        # Ocak'ta "geçen ay" Aralık ve yıl doğru.
        ocak = Depo(db).okur_ligi(elif_, datetime(2027, 1, 5, 9, 0))
        assert (ocak.ay, ocak.yil, ocak.gecen_ay.ay, ocak.gecen_ay.yil) == ("Ocak", 2027, "Aralık", 2026)


def test_kalan_gun(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        elif_ = _ogrenci(db, "260001", "Elif Kaya")
        db.commit()
        depo = Depo(db)
        assert depo.okur_ligi(elif_, datetime(2026, 12, 26, 8, 0)).kalan_gun == 5
        assert depo.okur_ligi(elif_, datetime(2026, 12, 31, 23, 0)).kalan_gun == 0
        assert depo.okur_ligi(elif_, datetime(2027, 2, 1, 8, 0)).kalan_gun == 27


# --- Katılım ve gizlilik ------------------------------------------------------------


def test_katilmayan_gorunmez(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        elif_ = _ogrenci(db, "260001", "Elif Kaya")
        mert = _ogrenci(db, "260002", "Mert Aydın", siralamada=False)
        n = _kitaplar(db, 2)
        _odunc(db, n[0], elif_, _gun(2), _gun(5))
        _odunc(db, n[1], mert, _gun(2), _gun(5))
        db.commit()
        assert _sayilar(Depo(db).okur_ligi(elif_, SIMDI)) == [("Elif K.", 1)]
        # Mert kendi sayfasını açınca da kendini listede görmez, ilk 3 hesabı yok.
        lig = Depo(db).okur_ligi(mert, SIMDI)
        assert lig.katiliyorum is False
        assert lig.benim_satirim is None and lig.ilk3_icin_gereken is None


def test_gizli_bilgi_donmez(client, uye_token, test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        elif_ = db.get(KullaniciDB, 2)
        elif_.siralamada = True
        n = _kitaplar(db, 1)
        _odunc(db, n[0], elif_, datetime.now() - timedelta(minutes=5))  # bu ay, aktif
        db.commit()
    cevap = client.get("/okur-ligi", headers=_baslik(uye_token))
    assert cevap.status_code == 200
    metin = cevap.text
    for gizli in ("260001", "Kaya", "Bilgisayar", "Mühendislik", "example.com", "Kitap 1", "T001-1"):
        assert gizli not in metin, gizli
    assert cevap.json()["siralama"][0]["ad"] == "Elif K."
    assert set(cevap.json()["siralama"][0]) == {"sira", "ad", "kitapSayisi", "benim"}


def test_gorunen_ad_kurali():
    assert gorunen_ad("Elif Kaya") == "Elif K."
    assert gorunen_ad("Ayşe Nur Koç") == "Ayşe Nur K."
    assert gorunen_ad("  Deniz   Şahin ") == "Deniz Ş."
    assert gorunen_ad("Ece İnce") == "Ece İ."
    assert gorunen_ad("Cem") == "Cem"
    assert gorunen_ad(None) is None


def test_katil_ve_cik(client, uye2_token):
    # 260002 katılmamış: listede yok. Katılınca görünür (bu ay kitabı yoksa satırı yok ama katılır).
    cevap = client.put("/okur-ligi/katilim", json={"katiliyor": True}, headers=_baslik(uye2_token))
    assert cevap.status_code == 200
    assert cevap.json()["katiliyorum"] is True
    assert cevap.json()["gorunenAdim"] == "Mert A."
    assert cevap.json()["ilk3IcinGereken"] == 1  # kimse yok: bir kitap yeter
    cevap = client.put("/okur-ligi/katilim", json={"katiliyor": False}, headers=_baslik(uye2_token))
    assert cevap.status_code == 200
    assert cevap.json()["katiliyorum"] is False


def test_profili_eksik_katilamaz_409(client, test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        yeni = _ogrenci(db, "260003", "Yeni Üye", siralamada=False, profil_tam=False)
        db.commit()
        token = token_uret(yeni)
    cevap = client.put("/okur-ligi/katilim", json={"katiliyor": True}, headers=_baslik(token))
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == "Önce Profilim'deki bilgilerini tamamla."
    # Çıkmak her zaman serbest.
    assert client.put("/okur-ligi/katilim", json={"katiliyor": False}, headers=_baslik(token)).status_code == 200


def test_okur_ligi_tokensiz_401_kutuphaneci_403(client, kutuphaneci_token):
    assert client.get("/okur-ligi").status_code == 401
    assert client.put("/okur-ligi/katilim", json={"katiliyor": True}).status_code == 401
    assert client.get("/okur-ligi", headers=_baslik(kutuphaneci_token)).status_code == 403
    cevap = client.put("/okur-ligi/katilim", json={"katiliyor": True}, headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 403


# --- İlk 3, ilk 10 ve Ayın Okuru ---------------------------------------------------------


def test_ilk3_icin_gereken_ve_ilk10_disindaki_satir(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        n = _kitaplar(db, 12)
        ogrenciler = []
        # 11 öğrenci: ilki 12 kitap, sonrakiler birer eksik ... sonuncusu (ben) 2 kitap.
        for sira in range(11):
            ogrenci = _ogrenci(db, f"26{sira + 10:04d}", f"Ad{sira} Soyad")
            for kitap in range(12 - sira):
                _odunc(db, n[kitap], ogrenci, _gun(1 + kitap, saat=8 + sira), _gun(2 + kitap, saat=8 + sira))
            ogrenciler.append(ogrenci)
        db.commit()
        ben = ogrenciler[-1]
        lig = Depo(db).okur_ligi(ben, SIMDI)
        assert len(lig.siralama) == 10
        assert not any(satir.benim for satir in lig.siralama)
        assert (lig.benim_satirim.sira, lig.benim_satirim.kitap_sayisi) == (11, 2)
        assert lig.ilk3_icin_gereken == 10 - 2 + 1  # 3.'nün 10 kitabını geçmek için 9
        # İlk 3'teki öğrencide None ("İlk 3'tesin!").
        assert Depo(db).okur_ligi(ogrenciler[2], SIMDI).ilk3_icin_gereken is None


def test_gecen_ayin_ilk3u_profilde_ayin_okuru(client, uye_token, uye2_token, test_db_session_fabrikasi):
    simdi = datetime.now()
    gecen_ay = (simdi.replace(day=1) - timedelta(days=1)).replace(day=10, hour=10)
    with test_db_session_fabrikasi() as db:
        elif_ = db.get(KullaniciDB, 2)
        elif_.siralamada = True
        n = _kitaplar(db, 1)
        _odunc(db, n[0], elif_, gecen_ay, gecen_ay + timedelta(days=2))
        db.commit()
    lig = client.get("/okur-ligi", headers=_baslik(uye_token)).json()
    assert [s["ad"] for s in lig["gecenAy"]["ilkUc"]] == ["Elif K."]
    profil = client.get("/profil", headers=_baslik(uye_token)).json()
    ay_adlari = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
                 "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
    assert profil["ayinOkuru"] == f"{ay_adlari[gecen_ay.month - 1]} {gecen_ay.year}"
    # Katılmayan ve ilk 3'te olmayan öğrencide rozet yok.
    assert client.get("/profil", headers=_baslik(uye2_token)).json()["ayinOkuru"] is None
