"""Kayıt ve giriş rotaları için testler.

Öğrenci okul numarasıyla kaydolur: `kullaniciAdi` 6-12 rakam (metin, baştaki sıfırlar korunur).
"""

from app.guvenlik import token_dogrula

NUMARA = "202600003"


def test_kayit_basarili_201(client):
    cevap = client.post("/auth/kayit", json={"kullaniciAdi": NUMARA, "sifre": "gizli-sifre-1"})
    assert cevap.status_code == 201
    kullanici = cevap.json()
    assert kullanici["kullaniciAdi"] == NUMARA
    assert kullanici["rol"] == "uye"
    # Cevapta şifre ya da şifre özeti ASLA yer almaz.
    assert "sifre" not in kullanici
    assert "sifreOzeti" not in kullanici


def test_kayit_rol_gonderilse_de_uye(client):
    cevap = client.post(
        "/auth/kayit",
        json={"kullaniciAdi": NUMARA, "sifre": "gizli-sifre-1", "rol": "kutuphaneci"},
    )
    assert cevap.status_code == 201
    assert cevap.json()["rol"] == "uye"


def test_kayit_tekrar_okul_numarasi_409(client):
    veri = {"kullaniciAdi": NUMARA, "sifre": "gizli-sifre-1"}
    assert client.post("/auth/kayit", json=veri).status_code == 201

    ikinci = client.post("/auth/kayit", json=veri)
    assert ikinci.status_code == 409
    assert ikinci.json()["detail"] == "Bu okul numarası zaten kayıtlı"


def test_kayit_bos_alan_422(client):
    bos_numara = client.post("/auth/kayit", json={"kullaniciAdi": "", "sifre": "gizli-sifre-1"})
    bos_sifre = client.post("/auth/kayit", json={"kullaniciAdi": NUMARA, "sifre": ""})
    assert bos_numara.status_code == 422
    assert bos_sifre.status_code == 422


def test_kayit_gecersiz_okul_numarasi_422(client):
    # Harf, 5 hane, 13 hane, boşluk, eksi işareti: hiçbiri kabul edilmez.
    for numara in ("ayse", "20260a001", "12345", "1" * 13, "2026 0001", "-202600003"):
        cevap = client.post("/auth/kayit", json={"kullaniciAdi": numara, "sifre": "gizli-sifre-1"})
        assert cevap.status_code == 422, numara


def test_kayit_sinirdaki_hane_sayilari_201(client):
    for numara in ("123456", "1" * 12):
        cevap = client.post("/auth/kayit", json={"kullaniciAdi": numara, "sifre": "gizli-sifre-1"})
        assert cevap.status_code == 201, numara


def test_kayit_bastaki_sifirlar_korunur(client):
    kayit = client.post("/auth/kayit", json={"kullaniciAdi": "000123456", "sifre": "gizli-sifre-1"})
    assert kayit.status_code == 201
    assert kayit.json()["kullaniciAdi"] == "000123456"
    # Aynı numarayla giriş yapılır; sıfırsız hâli başka bir numaradır.
    giris = client.post("/auth/token", data={"username": "000123456", "password": "gizli-sifre-1"})
    assert giris.status_code == 200
    sifirsiz = client.post("/auth/token", data={"username": "123456", "password": "gizli-sifre-1"})
    assert sifirsiz.status_code == 401


def test_kayit_okul_numarasi_profile_yazilir(client):
    client.post("/auth/kayit", json={"kullaniciAdi": "000123456", "sifre": "gizli-sifre-1"})
    token = client.post(
        "/auth/token", data={"username": "000123456", "password": "gizli-sifre-1"}
    ).json()["access_token"]
    profil = client.get("/profil", headers={"Authorization": f"Bearer {token}"}).json()
    assert profil == {"adSoyad": None, "ogrenciNo": "000123456", "bolum": None, "ePosta": None, "tamam": False}


def test_kayit_uzun_sifre_422(client):
    # 73 ASCII harf = 73 bayt; 37 "ç" = 74 bayt (karakter sayısı 72'den az olsa da).
    for sifre in ("a" * 73, "ç" * 37):
        cevap = client.post("/auth/kayit", json={"kullaniciAdi": NUMARA, "sifre": sifre})
        assert cevap.status_code == 422


def test_kayit_tam_72_bayt_sifre_201_ve_giris(client):
    # Sınırın tam üstü değil, tam kendisi kabul edilmeli: 72 "a" ve 36 "ç" (72 bayt).
    for numara, sifre in (("202600101", "a" * 72), ("202600102", "ç" * 36)):
        kayit = client.post("/auth/kayit", json={"kullaniciAdi": numara, "sifre": sifre})
        assert kayit.status_code == 201

        giris = client.post("/auth/token", data={"username": numara, "password": sifre})
        assert giris.status_code == 200


def test_giris_basarili_token_doner(client):
    client.post("/auth/kayit", json={"kullaniciAdi": NUMARA, "sifre": "gizli-sifre-1"})

    cevap = client.post("/auth/token", data={"username": NUMARA, "password": "gizli-sifre-1"})
    assert cevap.status_code == 200
    govde = cevap.json()
    assert govde["token_type"] == "bearer"
    # Ön yüz rolü token'dan okuyacak: payload'da rol olmalı.
    assert token_dogrula(govde["access_token"])["rol"] == "uye"


def test_giris_kutuphaneci_rolu_tokenda(client, _tohum_kullanicilar):
    # Personel hesabı okul numarası kuralına tabi değil: "kutuphaneci" adıyla giriş yapar.
    cevap = client.post(
        "/auth/token", data={"username": "kutuphaneci", "password": "kutuphaneci123"}
    )
    assert cevap.status_code == 200
    assert token_dogrula(cevap.json()["access_token"])["rol"] == "kutuphaneci"


def test_giris_yanlis_sifre_ve_olmayan_kullanici_ayni_401(client):
    client.post("/auth/kayit", json={"kullaniciAdi": NUMARA, "sifre": "gizli-sifre-1"})

    yanlis_sifre = client.post("/auth/token", data={"username": NUMARA, "password": "yanlis"})
    olmayan = client.post("/auth/token", data={"username": "202699999", "password": "yanlis"})
    assert yanlis_sifre.status_code == 401
    assert olmayan.status_code == 401
    # Mesaj aynı: hangi numaranın kayıtlı olduğu anlaşılamaz.
    assert yanlis_sifre.json()["detail"] == olmayan.json()["detail"]


def test_giris_uzun_sifre_401(client):
    client.post("/auth/kayit", json={"kullaniciAdi": NUMARA, "sifre": "gizli-sifre-1"})

    cevap = client.post("/auth/token", data={"username": NUMARA, "password": "a" * 73})
    assert cevap.status_code == 401


def test_docs_kayit_ornegi_gecerli(client):
    # /docs'taki örnek gövde gerçekten kabul edilmeli (hoca oradan denerse 422 almasın).
    sema = client.get("/openapi.json").json()["components"]["schemas"]["KullaniciKayit"]
    ornek = sema["examples"][0]
    assert client.post("/auth/kayit", json=ornek).status_code == 201
