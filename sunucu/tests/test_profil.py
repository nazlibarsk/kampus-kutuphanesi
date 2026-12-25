"""Profil uç noktaları ve "profili eksik üyeye ödünç verilmez" kuralı için testler.

Öğrenci numarası kayıttaki okul numarasıdır; üye yalnız üç bilgiyi (ad soyad, bölüm,
e-posta) yazar. PUT gövdesindeki `ogrenciNo` yok sayılır.
"""

NUMARA = "202600010"  # _yeni_uye'nin okul numarası

PROFIL = {
    "adSoyad": "Deniz Yılmaz",
    "bolum": "Fizik",
    "ePosta": "deniz@example.com",
}

# Üç bilgi doldurulunca beklenen cevap (öğrenci no kayıttan gelir)
TAM_PROFIL = {**PROFIL, "ogrenciNo": NUMARA, "tamam": True}

PROFIL_ALANLARI = {"adSoyad", "ogrenciNo", "bolum", "ePosta", "ad_soyad", "ogrenci_no", "e_posta"}


def _baslik(token):
    return {"Authorization": f"Bearer {token}"}


def _yeni_uye(client, numara=NUMARA):
    """Kayıt uç noktasıyla profili eksik bir üye açar (yalnız okul numarası dolu); (id, token) döner."""
    kayit = client.post("/auth/kayit", json={"kullaniciAdi": numara, "sifre": "gizli-sifre-1"})
    assert kayit.status_code == 201
    token = client.post(
        "/auth/token", data={"username": numara, "password": "gizli-sifre-1"}
    ).json()["access_token"]
    return kayit.json()["id"], token


def _nusha_hazirla(client, kutuphaneci_token, barkod="B1"):
    baslik = _baslik(kutuphaneci_token)
    kitap = client.post(
        "/kitaplar",
        json={"baslik": "Kitap", "yazar": "Yazar", "isbn": barkod, "yayinYili": 2000, "kategori": "Roman"},
        headers=baslik,
    ).json()
    return client.post(f"/kitaplar/{kitap['id']}/nushalar", json={"barkod": barkod}, headers=baslik).json()


def _odunc_ver(client, kutuphaneci_token, nusha_id, kullanici_id):
    return client.post(
        "/oduncler", json={"nushaId": nusha_id, "kullaniciId": kullanici_id},
        headers=_baslik(kutuphaneci_token),
    )


def test_eksik_profille_odunc_409(client, kutuphaneci_token):
    uye_id, _ = _yeni_uye(client)
    nusha = _nusha_hazirla(client, kutuphaneci_token)
    cevap = _odunc_ver(client, kutuphaneci_token, nusha["id"], uye_id)
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == "Üye profilini tamamlamamış. Önce Profilim sayfasını doldurmalı."
    # Hiçbir şey yazılmadı: nüsha hâlâ rafta
    assert client.get(f"/kitaplar/{nusha['kitapId']}").json()["raftaSayisi"] == 1


def test_profil_tamamlaninca_odunc_201(client, kutuphaneci_token):
    uye_id, token = _yeni_uye(client)
    ilk = client.get("/profil", headers=_baslik(token)).json()
    assert ilk == {"adSoyad": None, "ogrenciNo": NUMARA, "bolum": None, "ePosta": None, "tamam": False}

    cevap = client.put("/profil", json=PROFIL, headers=_baslik(token))
    assert cevap.status_code == 200
    assert cevap.json() == TAM_PROFIL

    nusha = _nusha_hazirla(client, kutuphaneci_token)
    assert _odunc_ver(client, kutuphaneci_token, nusha["id"], uye_id).status_code == 201


def test_bir_alan_eksikse_odunc_409(client, kutuphaneci_token):
    uye_id, token = _yeni_uye(client)
    client.put("/profil", json={**PROFIL, "bolum": None}, headers=_baslik(token))
    nusha = _nusha_hazirla(client, kutuphaneci_token)
    assert _odunc_ver(client, kutuphaneci_token, nusha["id"], uye_id).status_code == 409


def test_yalniz_bosluk_bos_sayilir(client):
    _, token = _yeni_uye(client)
    cevap = client.put(
        "/profil",
        json={"adSoyad": "   ", "bolum": "\t", "ePosta": ""},
        headers=_baslik(token),
    )
    assert cevap.status_code == 200
    assert cevap.json() == {"adSoyad": None, "ogrenciNo": NUMARA, "bolum": None, "ePosta": None, "tamam": False}


def test_herkes_yalniz_kendi_profilini_gorur(client, uye_token, uye2_token, kutuphaneci_token):
    # Yolda kimlik yok: uye2 kendi bilgilerini görür, uye1'inkini değil.
    assert client.get("/profil", headers=_baslik(uye2_token)).json()["adSoyad"] == "Mert Aydın"
    assert client.get("/profil", headers=_baslik(uye_token)).json()["adSoyad"] == "Elif Kaya"
    # uye2'nin güncellemesi uye1'i etkilemez
    client.put("/profil", json=PROFIL, headers=_baslik(uye2_token))
    assert client.get("/profil", headers=_baslik(uye_token)).json()["adSoyad"] == "Elif Kaya"


def test_profil_kutuphaneci_403_tokensiz_401(client, kutuphaneci_token):
    assert client.get("/profil", headers=_baslik(kutuphaneci_token)).status_code == 403
    assert client.put("/profil", json=PROFIL, headers=_baslik(kutuphaneci_token)).status_code == 403
    assert client.get("/profil").status_code == 401
    assert client.put("/profil", json=PROFIL).status_code == 401


def test_profil_bilgisi_baska_cevaplarda_yok(client, kutuphaneci_token, _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    nusha = _nusha_hazirla(client, kutuphaneci_token)
    odunc = _odunc_ver(client, kutuphaneci_token, nusha["id"], uye1.id).json()
    kayit = client.post("/auth/kayit", json={"kullaniciAdi": "202600011", "sifre": "gizli-sifre-1"}).json()
    liste = client.get("/oduncler", headers=_baslik(kutuphaneci_token)).json()
    for cevap in (odunc, kayit, *liste):
        assert PROFIL_ALANLARI.isdisjoint(cevap.keys())


def test_put_profil_ogrenci_no_yok_sayilir(client, uye_token, uye2_token):
    # uye2, uye1'in numarasını (ya da herhangi bir numarayı) gönderse de kendi numarası kalır.
    for gonderilen in ("202600001", "999", "harf", None):
        cevap = client.put("/profil", json={**PROFIL, "ogrenciNo": gonderilen}, headers=_baslik(uye2_token))
        assert cevap.status_code == 200
        assert cevap.json()["ogrenciNo"] == "202600002"
    # uye1'in numarası da değişmedi
    assert client.get("/profil", headers=_baslik(uye_token)).json()["ogrenciNo"] == "202600001"


def test_gecersiz_profil_degeri_422(client):
    _, token = _yeni_uye(client)
    baslik = _baslik(token)
    for degisiklik in (
        {"ePosta": "adres-degil"},
        {"ePosta": "a b@example.com"},
        {"adSoyad": "x" * 101},
        {"bolum": "x" * 101},
    ):
        assert client.put("/profil", json={**PROFIL, **degisiklik}, headers=baslik).status_code == 422


def _nushasiz_kitap(client, kutuphaneci_token):
    """Rafta nüshası olmayan (hiç nüshası olmayan) bir kitap: rezerve edilebilir (karar 5)."""
    return client.post(
        "/kitaplar",
        json={"baslik": "Nüshasız", "yazar": "Yazar", "isbn": "X1", "yayinYili": 2000, "kategori": "Roman"},
        headers=_baslik(kutuphaneci_token),
    ).json()


def test_eksik_profille_rezervasyon_409(client, kutuphaneci_token):
    _, token = _yeni_uye(client)
    kitap = _nushasiz_kitap(client, kutuphaneci_token)
    cevap = client.post("/rezervasyonlar", json={"kitapId": kitap["id"]}, headers=_baslik(token))
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == "Önce profil bilgilerini tamamlamalısın."
    # Hiçbir şey yazılmadı
    assert client.get("/rezervasyonlar/benim", headers=_baslik(token)).json() == []


def test_profil_tamamlaninca_rezervasyon_201(client, kutuphaneci_token):
    _, token = _yeni_uye(client)
    kitap = _nushasiz_kitap(client, kutuphaneci_token)
    client.put("/profil", json=PROFIL, headers=_baslik(token))
    cevap = client.post("/rezervasyonlar", json={"kitapId": kitap["id"]}, headers=_baslik(token))
    assert cevap.status_code == 201


def test_profil_sonradan_bosalinca_iptal_ve_listeleme_etkilenmez(client, kutuphaneci_token):
    _, token = _yeni_uye(client)
    kitap = _nushasiz_kitap(client, kutuphaneci_token)
    client.put("/profil", json=PROFIL, headers=_baslik(token))
    rez = client.post("/rezervasyonlar", json={"kitapId": kitap["id"]}, headers=_baslik(token)).json()
    bos = {"adSoyad": None, "bolum": None, "ePosta": None}
    client.put("/profil", json=bos, headers=_baslik(token))
    assert len(client.get("/rezervasyonlar/benim", headers=_baslik(token)).json()) == 1
    assert client.delete(f"/rezervasyonlar/{rez['id']}", headers=_baslik(token)).status_code == 204


def test_profil_sonradan_bosalinca_sure_uzatma_etkilenmez(client, kutuphaneci_token):
    uye_id, token = _yeni_uye(client)
    client.put("/profil", json=PROFIL, headers=_baslik(token))
    nusha = _nusha_hazirla(client, kutuphaneci_token)
    odunc = _odunc_ver(client, kutuphaneci_token, nusha["id"], uye_id).json()
    bos = {"adSoyad": None, "bolum": None, "ePosta": None}
    assert client.put("/profil", json=bos, headers=_baslik(token)).json()["tamam"] is False
    assert client.post(f"/oduncler/{odunc['id']}/uzat", headers=_baslik(token)).status_code == 200
