"""Okuma hedefi ve rozet testleri (`GET /okuma`, `PUT /okuma/hedef`, Hesabım'daki iki kart).

Hesap testleri Depo'yu sabit bir "şimdi" ile çağırır (2026-12-20 12:00, Türkiye saati) ve
ödünç kayıtlarını doğrudan ekler (Okur Ligi testleriyle aynı kalıp); sonuç testin çalıştığı güne
bağlı kalmaz. Uç nokta testleri TestClient kullanır.
"""

from datetime import datetime, timedelta

from app.depo import Depo
from app.orm_modeller import KitapDB, NushaDB, OduncDB
from tests.test_okur_ligi import _gun, _kitaplar, _ogrenci

SIMDI = datetime(2026, 12, 20, 12, 0)


def _baslik(token):
    return {"Authorization": f"Bearer {token}"}


def _odunc(db, nusha, ogrenci, alis, iade=None, gun_sure=14):
    """`alis`/`iade` datetime; iade yoksa aktif. Son iade `alis + gun_sure` gün."""
    db.add(OduncDB(nusha=nusha, kullanici=ogrenci, alis_tarihi=alis.isoformat(),
                   son_iade_tarihi=(alis + timedelta(days=gun_sure)).isoformat(),
                   iade_tarihi=iade.isoformat() if iade else None,
                   durum="iade_edildi" if iade else "aktif"))


def _rozet(ozet, kod):
    return next(r for r in ozet.rozetler if r.kod == kod)


def _ozet(db, ogrenci):
    db.commit()
    return Depo(db).okuma_ozeti(ogrenci, SIMDI)


# --- Hedef (uç nokta) ------------------------------------------------------------


def test_hedef_koy_degistir_kaldir(client, uye_token):
    baslik = _baslik(uye_token)
    ilk = client.get("/okuma", headers=baslik).json()
    assert ilk["aylikHedef"] is None
    assert [r["kod"] for r in ilk["rozetler"]] == ["ilk_kitap", "zamaninda", "tur_gezgini", "kitap_kurdu"]

    assert client.put("/okuma/hedef", json={"aylikHedef": 5}, headers=baslik).json()["aylikHedef"] == 5
    assert client.get("/okuma", headers=baslik).json()["aylikHedef"] == 5  # saklandı
    assert client.put("/okuma/hedef", json={"aylikHedef": 20}, headers=baslik).json()["aylikHedef"] == 20
    assert client.put("/okuma/hedef", json={"aylikHedef": 1}, headers=baslik).json()["aylikHedef"] == 1
    assert client.put("/okuma/hedef", json={"aylikHedef": None}, headers=baslik).json()["aylikHedef"] is None
    assert client.get("/okuma", headers=baslik).json()["aylikHedef"] is None


def test_hedef_sinir_disi_422(client, uye_token):
    baslik = _baslik(uye_token)
    client.put("/okuma/hedef", json={"aylikHedef": 5}, headers=baslik)
    for govde in ({"aylikHedef": 0}, {"aylikHedef": 21}, {"aylikHedef": -3}, {"aylikHedef": "beş"},
                  {"aylikHedef": 2.5}, {}):
        assert client.put("/okuma/hedef", json=govde, headers=baslik).status_code == 422, govde
    # Hatalı istekler hedefi değiştirmedi
    assert client.get("/okuma", headers=baslik).json()["aylikHedef"] == 5


def test_okuma_yetkileri(client, kutuphaneci_token, uye_token, uye2_token):
    assert client.get("/okuma").status_code == 401
    assert client.put("/okuma/hedef", json={"aylikHedef": 5}).status_code == 401
    assert client.get("/okuma", headers=_baslik(kutuphaneci_token)).status_code == 403
    assert client.put("/okuma/hedef", json={"aylikHedef": 5},
                      headers=_baslik(kutuphaneci_token)).status_code == 403
    # Herkes yalnız kendi hedefini görür ve değiştirir (yolda kimlik yok)
    client.put("/okuma/hedef", json={"aylikHedef": 7}, headers=_baslik(uye_token))
    assert client.get("/okuma", headers=_baslik(uye2_token)).json()["aylikHedef"] is None


# --- Aylık sayım (Okur Ligi'nin kuralı) ------------------------------------------


def test_bu_ay_okunan_lig_kuraliyla_katilmayanda_da(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        ogrenci = _ogrenci(db, "260001", "Elif Kaya", siralamada=False)  # lige katılmamış
        n = _kitaplar(db, 5)
        _odunc(db, n[0], ogrenci, _gun(2), _gun(9))  # bu ay, iade edildi: sayılır
        _odunc(db, n[1], ogrenci, _gun(10))  # bu ay, aktif: sayılır
        _odunc(db, n[0], ogrenci, _gun(12), _gun(15))  # aynı kitap ikinci kez: sayılmaz
        _odunc(db, n[2], ogrenci, _gun(14, 9), _gun(14, 17))  # aynı gün iade: sayılmaz
        _odunc(db, n[3], ogrenci, datetime(2026, 11, 28, 10), datetime(2026, 12, 3, 10))  # geçen ay alındı
        ozet = _ozet(db, ogrenci)
        assert ozet.bu_ay_okunan == 2
        assert (ozet.ay, ozet.yil, ozet.kalan_gun) == ("Aralık", 2026, 11)


def test_kalan_gun_ayin_son_gunu_sifir(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        ogrenci = _ogrenci(db, "260001", "Elif Kaya")
        db.commit()
        depo = Depo(db)
        assert depo.okuma_ozeti(ogrenci, datetime(2026, 12, 31, 23, 0)).kalan_gun == 0
        assert depo.okuma_ozeti(ogrenci, datetime(2027, 2, 1, 8, 0)).kalan_gun == 27
        assert depo.okuma_ozeti(ogrenci, datetime(2027, 1, 1, 8, 0)).ay == "Ocak"


# --- Rozetler: bir eksikte yok, tamamında var ------------------------------------


def test_ilk_kitap_rozeti(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        ogrenci = _ogrenci(db, "260001", "Elif Kaya")
        n = _kitaplar(db, 1)
        rozet = _rozet(_ozet(db, ogrenci), "ilk_kitap")
        assert (rozet.kazanildi, rozet.sayi, rozet.gereken) == (False, 0, 1)
        _odunc(db, n[0], ogrenci, _gun(5))  # aktif ödünç de sayılır
        rozet = _rozet(_ozet(db, ogrenci), "ilk_kitap")
        assert (rozet.kazanildi, rozet.sayi) == (True, 1)


def test_zamaninda_rozeti_gec_iade_sayilmaz(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        ogrenci = _ogrenci(db, "260001", "Elif Kaya")
        n = _kitaplar(db, 5)
        _odunc(db, n[0], ogrenci, _gun(1), _gun(5))
        # Son iade GÜNÜ içinde (saati geçse de) zamanında: 1 Aralık 10:00 + 14 gün = 15 Aralık
        _odunc(db, n[1], ogrenci, _gun(1), _gun(15, 18))
        _odunc(db, n[2], ogrenci, _gun(1), _gun(16))  # bir gün geç: sayılmaz
        _odunc(db, n[3], ogrenci, _gun(10))  # aktif: henüz iade yok, sayılmaz
        rozet = _rozet(_ozet(db, ogrenci), "zamaninda")
        assert (rozet.kazanildi, rozet.sayi, rozet.gereken) == (False, 2, 3)
        _odunc(db, n[4], ogrenci, _gun(2), _gun(8))
        rozet = _rozet(_ozet(db, ogrenci), "zamaninda")
        assert (rozet.kazanildi, rozet.sayi) == (True, 3)


def test_tur_gezgini_rozeti(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        ogrenci = _ogrenci(db, "260001", "Elif Kaya")
        nushalar = []
        for sira, kategori in enumerate(["Roman", "Roman", "Bilim", "Tarih"], start=1):
            kitap = KitapDB(baslik=f"Tür {sira}", yazar="Yazar", isbn=f"978-7-{sira:03d}",
                            yayin_yili=2000, kategori=kategori)
            kitap.nushalar = [NushaDB(barkod=f"G{sira}-1", durum="rafta")]
            db.add(kitap)
            nushalar.append(kitap.nushalar[0])
        db.flush()
        _odunc(db, nushalar[0], ogrenci, _gun(1), _gun(3))
        _odunc(db, nushalar[1], ogrenci, _gun(4), _gun(6))  # aynı tür ikinci kitap
        _odunc(db, nushalar[2], ogrenci, _gun(7), _gun(9))
        rozet = _rozet(_ozet(db, ogrenci), "tur_gezgini")
        assert (rozet.kazanildi, rozet.sayi, rozet.gereken) == (False, 2, 3)
        _odunc(db, nushalar[3], ogrenci, _gun(10))
        rozet = _rozet(_ozet(db, ogrenci), "tur_gezgini")
        assert (rozet.kazanildi, rozet.sayi) == (True, 3)


def test_kitap_kurdu_rozeti(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        ogrenci = _ogrenci(db, "260001", "Elif Kaya")
        n = _kitaplar(db, 10)
        for sira in range(9):
            alis = datetime(2026, 1 + sira, 3, 10)  # farklı aylar: geçmiş aylar da sayılır
            _odunc(db, n[sira], ogrenci, alis, alis + timedelta(days=5))
        _odunc(db, n[0], ogrenci, _gun(1), _gun(3))  # aynı kitap tekrar: sayılmaz
        rozet = _rozet(_ozet(db, ogrenci), "kitap_kurdu")
        assert (rozet.kazanildi, rozet.sayi, rozet.gereken) == (False, 9, 10)
        _odunc(db, n[9], ogrenci, _gun(5))
        rozet = _rozet(_ozet(db, ogrenci), "kitap_kurdu")
        assert (rozet.kazanildi, rozet.sayi) == (True, 10)


def test_ayni_gun_iade_hicbir_rozette_sayilmaz(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        ogrenci = _ogrenci(db, "260001", "Elif Kaya")
        n = _kitaplar(db, 3)
        for sira in range(3):
            _odunc(db, n[sira], ogrenci, _gun(1 + sira, 9), _gun(1 + sira, 17))
        ozet = _ozet(db, ogrenci)
        assert [(r.kod, r.sayi, r.kazanildi) for r in ozet.rozetler] == [
            ("ilk_kitap", 0, False), ("zamaninda", 0, False),
            ("tur_gezgini", 0, False), ("kitap_kurdu", 0, False),
        ]
        assert ozet.bu_ay_okunan == 0


def test_baskasinin_oduncleri_sayilmaz(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        elif_ = _ogrenci(db, "260001", "Elif Kaya")
        mert = _ogrenci(db, "260002", "Mert Aydın")
        n = _kitaplar(db, 2)
        _odunc(db, n[0], mert, _gun(1), _gun(3))
        _odunc(db, n[1], mert, _gun(4))
        ozet = _ozet(db, elif_)
        assert ozet.bu_ay_okunan == 0
        assert all(r.sayi == 0 for r in ozet.rozetler)


# --- Yıllık toplam (aynı sayım fonksiyonu, yıl aralığıyla) -----------------------


def test_bu_yil_farkli_kitaplar_sayilir(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        ogrenci = _ogrenci(db, "260001", "Elif Kaya", siralamada=False)  # lige katılmamış
        n = _kitaplar(db, 4)
        _odunc(db, n[0], ogrenci, datetime(2026, 2, 3, 10), datetime(2026, 2, 10, 10))
        _odunc(db, n[1], ogrenci, datetime(2026, 6, 3, 10), datetime(2026, 6, 10, 10))
        _odunc(db, n[2], ogrenci, _gun(10))  # aktif ödünç de sayılır
        ozet = _ozet(db, ogrenci)
        assert (ozet.yil, ozet.bu_yil_okunan, ozet.bu_ay_okunan) == (2026, 3, 1)


def test_iki_ayri_ayda_ayni_kitap_yilda_bir(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        ogrenci = _ogrenci(db, "260001", "Elif Kaya")
        n = _kitaplar(db, 2)
        _odunc(db, n[0], ogrenci, datetime(2026, 3, 3, 10), datetime(2026, 3, 10, 10))
        _odunc(db, n[0], ogrenci, datetime(2026, 9, 3, 10), datetime(2026, 9, 10, 10))
        _odunc(db, n[0], ogrenci, _gun(5), _gun(8))  # aynı kitap bu ay üçüncü kez
        ozet = _ozet(db, ogrenci)
        assert ozet.bu_yil_okunan == 1
        assert ozet.bu_ay_okunan == 1  # bu ayın sayımında yine sayılır


def test_yil_siniri_31_aralik_1_ocak(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        ogrenci = _ogrenci(db, "260001", "Elif Kaya")
        n = _kitaplar(db, 3)
        _odunc(db, n[0], ogrenci, datetime(2025, 12, 31, 23, 50), datetime(2026, 1, 5, 10))  # geçen yıl
        _odunc(db, n[1], ogrenci, datetime(2026, 1, 1, 0, 5), datetime(2026, 1, 5, 10))  # bu yılın ilk dakikaları
        _odunc(db, n[2], ogrenci, datetime(2026, 12, 31, 22, 0))  # yılın son günü, aktif
        db.commit()
        depo = Depo(db)
        assert depo.okuma_ozeti(ogrenci, datetime(2026, 12, 31, 23, 0)).bu_yil_okunan == 2
        # Ertesi gün yeni yıl: 2026'nın ödünçleri artık sayılmaz
        yeni_yil = depo.okuma_ozeti(ogrenci, datetime(2027, 1, 1, 8, 0))
        assert (yeni_yil.yil, yeni_yil.bu_yil_okunan) == (2027, 0)
        # Geçen yılın son günü bakılınca 31 Aralık 2025'teki sayılır, 1 Ocak 2026'daki sayılmaz
        assert depo.okuma_ozeti(ogrenci, datetime(2025, 12, 31, 23, 55)).bu_yil_okunan == 1


def test_ayni_gun_iade_yilda_sayilmaz(test_db_session_fabrikasi):
    with test_db_session_fabrikasi() as db:
        ogrenci = _ogrenci(db, "260001", "Elif Kaya")
        n = _kitaplar(db, 2)
        _odunc(db, n[0], ogrenci, datetime(2026, 4, 3, 9), datetime(2026, 4, 3, 17))  # aynı gün
        _odunc(db, n[1], ogrenci, datetime(2026, 4, 3, 9), datetime(2026, 4, 4, 9))  # ertesi gün: sayılır
        assert _ozet(db, ogrenci).bu_yil_okunan == 1


def test_bu_yil_okunan_uc_noktada(client, uye_token):
    cevap = client.get("/okuma", headers=_baslik(uye_token)).json()
    assert cevap["buYilOkunan"] == 0
    assert isinstance(cevap["yil"], int)
