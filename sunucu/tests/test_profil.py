"""Profil uç noktaları ve "profili eksik üyeye ödünç verilmez" kuralı için testler.

Öğrenci numarası kayıtta girilen numaradır; üye beş bilgiyi (ad soyad, fakülte, bölüm,
sınıf, e-posta) yazar. PUT gövdesindeki `ogrenciNo` yok sayılır. Fakülte, bölüm ve sınıf
`app/akademik.py` listesinden olmalı.
"""

from app.akademik import FAKULTELER, SINIFLAR

NUMARA = "260010"  # _yeni_uye'nin öğrenci numarası

PROFIL = {
    "adSoyad": "Deniz Yılmaz",
    "fakulte": "Fen Edebiyat Fakültesi",
    "bolum": "Fizik",
    "sinif": "2. sınıf",
    "ePosta": "deniz@example.com",
}

# Beş bilgi doldurulunca beklenen cevap (öğrenci no kayıttan gelir)
TAM_PROFIL = {**PROFIL, "ogrenciNo": NUMARA, "tamam": True, "ayinOkuru": None}

# Kayıttan hemen sonraki profil: yalnız öğrenci numarası dolu
BOS_PROFIL = {"adSoyad": None, "ogrenciNo": NUMARA, "fakulte": None, "bolum": None,
              "sinif": None, "ePosta": None, "tamam": False, "ayinOkuru": None}
BOS_GOVDE = {"adSoyad": None, "fakulte": None, "bolum": None, "sinif": None, "ePosta": None}

PROFIL_ALANLARI = {"adSoyad", "ogrenciNo", "fakulte", "bolum", "sinif", "ePosta",
                   "ad_soyad", "ogrenci_no", "e_posta"}


def _baslik(token):
    return {"Authorization": f"Bearer {token}"}


def _yeni_uye(client, numara=NUMARA):
    """Kayıt uç noktasıyla profili eksik bir üye açar (yalnız öğrenci numarası dolu); (id, token) döner."""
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
    assert cevap.json()["detail"] == "Üye profilini tamamlamamış, önce Profilim sayfasını doldurmalı"
    # Hiçbir şey yazılmadı: nüsha hâlâ rafta
    assert client.get(f"/kitaplar/{nusha['kitapId']}").json()["raftaSayisi"] == 1


def test_profil_tamamlaninca_odunc_201(client, kutuphaneci_token):
    uye_id, token = _yeni_uye(client)
    ilk = client.get("/profil", headers=_baslik(token)).json()
    assert ilk == BOS_PROFIL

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


def test_her_alan_dolu_olmadan_profil_tamam_sayilmaz(client):
    # Ad soyad, fakülte, bölüm, sınıf ve e-postanın her biri zorunlu.
    # (Fakülte boşsa bölüm de boş gönderilir: fakültesiz bölüm 422'dir.)
    _, token = _yeni_uye(client)
    for eksik in ({"adSoyad": None}, {"fakulte": None, "bolum": None}, {"bolum": None},
                  {"sinif": None}, {"ePosta": None}):
        cevap = client.put("/profil", json={**PROFIL, **eksik}, headers=_baslik(token))
        assert cevap.status_code == 200, eksik
        assert cevap.json()["tamam"] is False, eksik
    assert client.put("/profil", json=PROFIL, headers=_baslik(token)).json()["tamam"] is True


def test_yalniz_bosluk_bos_sayilir(client):
    _, token = _yeni_uye(client)
    cevap = client.put(
        "/profil",
        json={"adSoyad": "   ", "fakulte": " ", "bolum": "\t", "sinif": "", "ePosta": ""},
        headers=_baslik(token),
    )
    assert cevap.status_code == 200
    assert cevap.json() == BOS_PROFIL


def test_herkes_yalniz_kendi_profilini_gorur(client, uye_token, uye2_token, kutuphaneci_token):
    # Yolda kimlik yok: uye2 kendi bilgilerini görür, uye1'inkini değil.
    assert client.get("/profil", headers=_baslik(uye2_token)).json()["adSoyad"] == "Mert Aydın"
    assert client.get("/profil", headers=_baslik(uye_token)).json()["adSoyad"] == "Elif Kaya"
    # uye2'nin güncellemesi uye1'i etkilemez
    client.put("/profil", json=PROFIL, headers=_baslik(uye2_token))
    assert client.get("/profil", headers=_baslik(uye_token)).json()["adSoyad"] == "Elif Kaya"


def test_profil_tokensiz_401(client, _tohum_kullanicilar):
    assert client.get("/profil").status_code == 401
    assert client.put("/profil", json=PROFIL).status_code == 401


# --- Kütüphaneci profili ---------------------------------------------------------

# Kütüphanecide yalnız ad soyad var; öğrenciye ait alanlar ve e-posta hep boş,
# "profil eksik" kavramı yok (tamam her zaman true).
KUTUPHANECI_PROFILI = {"adSoyad": "Ayşe Demir", "ogrenciNo": None, "fakulte": None, "bolum": None,
                       "sinif": None, "ePosta": None, "tamam": True, "ayinOkuru": None}


def test_kutuphaneci_kendi_profilini_gorur(client, kutuphaneci_token):
    cevap = client.get("/profil", headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 200
    assert cevap.json() == KUTUPHANECI_PROFILI


def test_kutuphaneci_yalniz_adini_degistirir_ogrenci_alanlari_bos_kalir(client, kutuphaneci_token):
    # Öğrenciye ait alanlar (ve öğrenci no) gönderilse de yok sayılır.
    govde = {**PROFIL, "adSoyad": "Ayşe Yıldız", "ogrenciNo": "260099"}
    cevap = client.put("/profil", json=govde, headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 200
    beklenen = {**KUTUPHANECI_PROFILI, "adSoyad": "Ayşe Yıldız"}
    assert cevap.json() == beklenen
    assert client.get("/profil", headers=_baslik(kutuphaneci_token)).json() == beklenen


def test_kutuphaneci_adini_bosaltsa_da_profil_tamam(client, kutuphaneci_token):
    cevap = client.put("/profil", json=BOS_GOVDE, headers=_baslik(kutuphaneci_token))
    assert cevap.json() == {**KUTUPHANECI_PROFILI, "adSoyad": None}


def test_kutuphaneci_profili_uyeleri_etkilemez(client, kutuphaneci_token, uye_token):
    client.put("/profil", json={**BOS_GOVDE, "adSoyad": "Başka Ad"}, headers=_baslik(kutuphaneci_token))
    uye = client.get("/profil", headers=_baslik(uye_token)).json()
    assert uye["adSoyad"] == "Elif Kaya"
    assert uye["tamam"] is True


def test_profil_bilgisi_baska_cevaplarda_yok(client, kutuphaneci_token, _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    nusha = _nusha_hazirla(client, kutuphaneci_token)
    odunc = _odunc_ver(client, kutuphaneci_token, nusha["id"], uye1.id).json()
    kayit = client.post("/auth/kayit", json={"kullaniciAdi": "260011", "sifre": "gizli-sifre-1"}).json()
    liste = client.get("/oduncler", headers=_baslik(kutuphaneci_token)).json()
    for cevap in (odunc, kayit, *liste):
        assert PROFIL_ALANLARI.isdisjoint(cevap.keys())


def test_put_profil_ogrenci_no_yok_sayilir(client, uye_token, uye2_token):
    # uye2, uye1'in numarasını (ya da herhangi bir numarayı) gönderse de kendi numarası kalır.
    for gonderilen in ("260001", "999", "harf", None):
        cevap = client.put("/profil", json={**PROFIL, "ogrenciNo": gonderilen}, headers=_baslik(uye2_token))
        assert cevap.status_code == 200
        assert cevap.json()["ogrenciNo"] == "260002"
    # uye1'in numarası da değişmedi
    assert client.get("/profil", headers=_baslik(uye_token)).json()["ogrenciNo"] == "260001"


def test_gecersiz_profil_degeri_422(client):
    _, token = _yeni_uye(client)
    baslik = _baslik(token)
    for degisiklik in (
        {"ePosta": "adres-degil"},
        {"ePosta": "a b@example.com"},
        {"adSoyad": "x" * 101},
    ):
        assert client.put("/profil", json={**PROFIL, **degisiklik}, headers=baslik).status_code == 422


def test_listede_olmayan_secenek_422(client):
    _, token = _yeni_uye(client)
    baslik = _baslik(token)
    for degisiklik in (
        {"fakulte": "Hukuk Fakültesi", "bolum": None},  # listede olmayan fakülte
        {"bolum": "Astronomi"},  # fakültenin listesinde olmayan bölüm
        {"sinif": "5. sınıf"},  # listede olmayan sınıf
        {"sinif": "1"},
    ):
        cevap = client.put("/profil", json={**PROFIL, **degisiklik}, headers=baslik)
        assert cevap.status_code == 422, degisiklik
    # Hiçbir şey yazılmadı
    assert client.get("/profil", headers=baslik).json() == BOS_PROFIL


def test_fakulteye_ait_olmayan_bolum_422(client):
    _, token = _yeni_uye(client)
    baslik = _baslik(token)
    # İşletme var ama Mühendislik Fakültesi'nin bölümü değil
    yanlis = {**PROFIL, "fakulte": "Mühendislik Fakültesi", "bolum": "İşletme"}
    assert client.put("/profil", json=yanlis, headers=baslik).status_code == 422
    # Fakülte seçilmeden bölüm de olmaz
    fakultesiz = {**PROFIL, "fakulte": None, "bolum": "Fizik"}
    assert client.put("/profil", json=fakultesiz, headers=baslik).status_code == 422
    # Bölümsüz fakülte olur (yarım kayıt; profil tamam sayılmaz)
    bolumsuz = client.put("/profil", json={**PROFIL, "bolum": None}, headers=baslik)
    assert bolumsuz.status_code == 200
    assert bolumsuz.json()["fakulte"] == "Fen Edebiyat Fakültesi"


def test_secenekler_girissiz_200(client):
    cevap = client.get("/secenekler")
    assert cevap.status_code == 200
    govde = cevap.json()
    # Liste akademik.py ile aynı: 6 fakülte, her birinde 4-6 bölüm, 7 sınıf
    assert [f["ad"] for f in govde["fakulteler"]] == list(FAKULTELER)
    assert len(govde["fakulteler"]) == 6
    for fakulte in govde["fakulteler"]:
        assert 4 <= len(fakulte["bolumler"]) <= 6
        assert fakulte["bolumler"] == FAKULTELER[fakulte["ad"]]
    assert govde["siniflar"] == SINIFLAR
    assert govde["siniflar"] == ["Hazırlık", "1. sınıf", "2. sınıf", "3. sınıf", "4. sınıf",
                                 "Yüksek lisans", "Doktora"]


def _nushasiz_kitap(client, kutuphaneci_token):
    """Rafta nüshası olmayan (hiç nüshası olmayan) bir kitap: rezerve edilebilir (Z6: tek koşul rafta nüsha olmaması)."""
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
    assert cevap.json()["detail"] == "Önce profil bilgilerini tamamlamalısın"
    # Hiçbir şey yazılmadı
    assert client.get("/rezervasyonlar/benim", headers=_baslik(token)).json() == []


def test_profil_tamamlaninca_rezervasyon_201(client, kutuphaneci_token):
    _, token = _yeni_uye(client)
    kitap = _nushasiz_kitap(client, kutuphaneci_token)
    client.put("/profil", json=PROFIL, headers=_baslik(token))
    cevap = client.post("/rezervasyonlar", json={"kitapId": kitap["id"]}, headers=_baslik(token))
    assert cevap.status_code == 201


def test_tamamlanan_profil_bosaltilamaz_409(client):
    # Bir kez tamamlanan profilde zorunlu alanların hiçbiri boşaltılamaz; hiçbir şey yazılmaz.
    _, token = _yeni_uye(client)
    client.put("/profil", json=PROFIL, headers=_baslik(token))
    for eksik in ({"adSoyad": None}, {"adSoyad": "  "}, {"fakulte": None, "bolum": None},
                  {"bolum": None}, {"sinif": None}, {"ePosta": None}, BOS_GOVDE):
        cevap = client.put("/profil", json={**PROFIL, **eksik}, headers=_baslik(token))
        assert cevap.status_code == 409, eksik
        assert cevap.json()["detail"] == (
            "Bilgilerini bir kez tamamladın, zorunlu alanları boş bırakamazsın"
        )
    assert client.get("/profil", headers=_baslik(token)).json() == TAM_PROFIL


def test_tamamlanan_profil_degistirilebilir(client):
    _, token = _yeni_uye(client)
    client.put("/profil", json=PROFIL, headers=_baslik(token))
    yeni = {**PROFIL, "adSoyad": "Deniz Yılmaz Kara", "fakulte": "Mühendislik Fakültesi",
            "bolum": "Bilgisayar Mühendisliği", "sinif": "3. sınıf", "ePosta": "yeni@example.com"}
    cevap = client.put("/profil", json=yeni, headers=_baslik(token))
    assert cevap.status_code == 200
    assert cevap.json() == {**TAM_PROFIL, **yeni}


def test_eksik_profil_yarim_kaydedilir_ve_bosaltilabilir(client):
    # Hiç tamamlanmamış profil yarım kaydedilebilir ve yeniden boşaltılabilir (kural yalnız tamamlanınca).
    _, token = _yeni_uye(client)
    assert client.put("/profil", json={**BOS_GOVDE, "adSoyad": "Deniz"}, headers=_baslik(token)).status_code == 200
    cevap = client.put("/profil", json=BOS_GOVDE, headers=_baslik(token))
    assert cevap.status_code == 200
    assert cevap.json() == BOS_PROFIL
