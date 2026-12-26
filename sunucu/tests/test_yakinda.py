"""Panelin "Yakında gelecekler" ve "Takip" sekmeleri için testler:
beklenen tarihli (yakında) kitaplar ve kütüphanecinin aktif rezervasyon listesi."""

from datetime import date, timedelta

from app.orm_modeller import KitapDB

KITAP = {"baslik": "Beyaz Kale", "yazar": "Orhan Pamuk", "yayinYili": 1985, "kategori": "Roman"}


def _baslik(token):
    return {"Authorization": f"Bearer {token}"}


def _gun(kac_gun_sonra):
    return (date.today() + timedelta(days=kac_gun_sonra)).isoformat()


def _gelecek_kitap(client, kt, isbn, kac_gun_sonra=10, **ek):
    cevap = client.post("/kitaplar", json={**KITAP, **ek, "isbn": isbn,
                                           "beklenenTarih": _gun(kac_gun_sonra)}, headers=_baslik(kt))
    assert cevap.status_code == 201
    return cevap.json()


def _yakinda(client, kt):
    return client.get("/kitaplar/yakinda", headers=_baslik(kt))


# --- Yakında gelecekler -----------------------------------------------------------


def test_yakinda_listesi_yalniz_kutuphaneci(client, uye_token):
    assert client.get("/kitaplar/yakinda").status_code == 401
    assert _yakinda(client, uye_token).status_code == 403


def test_yakinda_listesi_tarihe_gore_sirali(client, kutuphaneci_token):
    sonra = _gelecek_kitap(client, kutuphaneci_token, "Y1", kac_gun_sonra=17, baslik="Sonra")
    once = _gelecek_kitap(client, kutuphaneci_token, "Y2", kac_gun_sonra=5, baslik="Önce")
    # Tarihsiz normal kitap listede yok
    client.post("/kitaplar", json={**KITAP, "isbn": "Y3"}, headers=_baslik(kutuphaneci_token))
    cevap = _yakinda(client, kutuphaneci_token)
    assert cevap.status_code == 200
    assert [k["id"] for k in cevap.json()] == [once["id"], sonra["id"]]
    assert cevap.json()[0]["beklenenTarih"] == _gun(5)


def test_yakinda_kitap_katalog_ve_detayda_tarihle_gorunur(client, kutuphaneci_token):
    kitap = _gelecek_kitap(client, kutuphaneci_token, "Y1")
    assert client.get(f"/kitaplar/{kitap['id']}").json()["beklenenTarih"] == _gun(10)
    liste = client.get("/kitaplar").json()
    assert next(k for k in liste if k["id"] == kitap["id"])["beklenenTarih"] == _gun(10)


def test_ilk_nusha_gelince_yakindan_cikar(client, kutuphaneci_token):
    kitap = _gelecek_kitap(client, kutuphaneci_token, "Y1")
    cevap = client.post(f"/kitaplar/{kitap['id']}/nushalar", json={"barkod": "YB-1"},
                        headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 201
    assert _yakinda(client, kutuphaneci_token).json() == []
    assert client.get(f"/kitaplar/{kitap['id']}").json()["beklenenTarih"] is None


def test_barkod_cakisirsa_beklenen_tarih_kalir(client, kutuphaneci_token):
    # Aynı commit: nüsha eklenemezse tarih de boşalmaz.
    normal = client.post("/kitaplar", json={**KITAP, "isbn": "Y0"}, headers=_baslik(kutuphaneci_token)).json()
    client.post(f"/kitaplar/{normal['id']}/nushalar", json={"barkod": "YB-1"}, headers=_baslik(kutuphaneci_token))
    kitap = _gelecek_kitap(client, kutuphaneci_token, "Y1")
    cevap = client.post(f"/kitaplar/{kitap['id']}/nushalar", json={"barkod": "YB-1"},
                        headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 409
    assert [k["id"] for k in _yakinda(client, kutuphaneci_token).json()] == [kitap["id"]]


def test_gecmis_beklenen_tarih_422(client, kutuphaneci_token):
    govde = {**KITAP, "isbn": "Y1", "beklenenTarih": _gun(-1)}
    cevap = client.post("/kitaplar", json=govde, headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 422
    assert cevap.json()["detail"] == "Beklenen tarih bugünden önce olamaz"
    # Bugün kabul edilir
    bugun = client.post("/kitaplar", json={**govde, "beklenenTarih": _gun(0)},
                        headers=_baslik(kutuphaneci_token))
    assert bugun.status_code == 201


def test_duzenlemede_degismeyen_gecmis_tarih_kalir(client, kutuphaneci_token, test_db_session_fabrikasi):
    # Tarihi geçmiş kitap (tohumdaki gibi) adı düzeltilirken 422 almaz; yeni geçmiş tarih 422.
    kitap = _gelecek_kitap(client, kutuphaneci_token, "Y1")
    # Tarihin geçmiş olması API'den yapılamaz: tohum gibi doğrudan veritabanına yazılır.
    with test_db_session_fabrikasi() as db:
        db.get(KitapDB, kitap["id"]).beklenen_tarih = _gun(-4)
        db.commit()
    govde = {**KITAP, "isbn": "Y1", "baslik": "Beyaz Kale (yeni baskı)", "beklenenTarih": _gun(-4)}
    assert client.put(f"/kitaplar/{kitap['id']}", json=govde, headers=_baslik(kutuphaneci_token)).status_code == 200
    govde["beklenenTarih"] = _gun(-2)
    assert client.put(f"/kitaplar/{kitap['id']}", json=govde, headers=_baslik(kutuphaneci_token)).status_code == 422


def test_nushasi_olan_kitaba_beklenen_tarih_409(client, kutuphaneci_token):
    kitap = client.post("/kitaplar", json={**KITAP, "isbn": "Y1"}, headers=_baslik(kutuphaneci_token)).json()
    client.post(f"/kitaplar/{kitap['id']}/nushalar", json={"barkod": "YB-1"}, headers=_baslik(kutuphaneci_token))
    govde = {**KITAP, "isbn": "Y1", "beklenenTarih": _gun(3)}
    cevap = client.put(f"/kitaplar/{kitap['id']}", json=govde, headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 409


def test_bekleyeni_olan_kitaba_beklenen_tarih_409(client, kutuphaneci_token, uye_token):
    # Nüshasız kitabı biri rezerve etti: artık "yakında" yapılamaz (sıradakiler sırasını kaybetmesin).
    kt = _baslik(kutuphaneci_token)
    kitap = client.post("/kitaplar", json={**KITAP, "isbn": "Y1"}, headers=kt).json()
    rez = client.post("/rezervasyonlar", json={"kitapId": kitap["id"]}, headers=_baslik(uye_token)).json()
    govde = {**KITAP, "isbn": "Y1", "beklenenTarih": _gun(3)}
    cevap = client.put(f"/kitaplar/{kitap['id']}", json=govde, headers=kt)
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == "Bu kitabı sırada bekleyenler var, beklenen tarih verilemez"
    assert client.get(f"/kitaplar/{kitap['id']}").json()["beklenenTarih"] is None
    # Tarihsiz düzenleme olur; rezervasyon iptal edilince tarih de verilebilir.
    assert client.put(f"/kitaplar/{kitap['id']}", json={**KITAP, "isbn": "Y1", "baslik": "Yeni"},
                      headers=kt).status_code == 200
    client.delete(f"/rezervasyonlar/{rez['id']}", headers=_baslik(uye_token))
    assert client.put(f"/kitaplar/{kitap['id']}", json=govde, headers=kt).status_code == 200


def test_yakinda_kitaba_rezervasyon_409(client, kutuphaneci_token, uye_token):
    kitap = _gelecek_kitap(client, kutuphaneci_token, "Y1")
    cevap = client.post("/rezervasyonlar", json={"kitapId": kitap["id"]}, headers=_baslik(uye_token))
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == "Bu kitap henüz kütüphaneye gelmedi"
    assert client.get("/rezervasyonlar/benim", headers=_baslik(uye_token)).json() == []


# --- Takip: aktif rezervasyonlar ---------------------------------------------------


def test_rezervasyon_listesi_yalniz_kutuphaneci(client, uye_token):
    assert client.get("/rezervasyonlar").status_code == 401
    assert client.get("/rezervasyonlar", headers=_baslik(uye_token)).status_code == 403


def test_rezervasyon_listesi_sirasi_ve_yalniz_aktifler(client, kutuphaneci_token, uye_token, uye2_token):
    # Nüshasız (rafta nüsha yok) iki kitap: önce uye2, sonra uye1 sıraya girer.
    kt = _baslik(kutuphaneci_token)
    k1 = client.post("/kitaplar", json={**KITAP, "isbn": "R1"}, headers=kt).json()
    k2 = client.post("/kitaplar", json={**KITAP, "isbn": "R2", "baslik": "İkinci"}, headers=kt).json()
    r1 = client.post("/rezervasyonlar", json={"kitapId": k1["id"]}, headers=_baslik(uye2_token)).json()
    r2 = client.post("/rezervasyonlar", json={"kitapId": k1["id"]}, headers=_baslik(uye_token)).json()
    r3 = client.post("/rezervasyonlar", json={"kitapId": k2["id"]}, headers=_baslik(uye_token)).json()
    # İptal edilen listede yok
    iptal = client.post("/rezervasyonlar", json={"kitapId": k2["id"]}, headers=_baslik(uye2_token)).json()
    client.delete(f"/rezervasyonlar/{iptal['id']}", headers=_baslik(uye2_token))

    cevap = client.get("/rezervasyonlar", headers=kt)
    assert cevap.status_code == 200
    liste = cevap.json()
    assert [r["id"] for r in liste] == [r1["id"], r2["id"], r3["id"]]  # önce gelen önde
    assert liste[0]["kullaniciAdi"] == "260002"
    assert liste[1]["kullaniciAdi"] == "260001"
    assert all(r["durum"] == "bekliyor" for r in liste)
