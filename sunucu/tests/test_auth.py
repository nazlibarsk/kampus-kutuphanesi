"""Kayıt ve giriş rotaları için testler."""

from app.guvenlik import token_dogrula


def test_kayit_basarili_201(client):
    cevap = client.post("/auth/kayit", json={"kullaniciAdi": "ayse", "sifre": "gizli-sifre-1"})
    assert cevap.status_code == 201
    kullanici = cevap.json()
    assert kullanici["kullaniciAdi"] == "ayse"
    assert kullanici["rol"] == "uye"
    # Cevapta şifre ya da şifre özeti ASLA yer almaz.
    assert "sifre" not in kullanici
    assert "sifreOzeti" not in kullanici


def test_kayit_rol_gonderilse_de_uye(client):
    cevap = client.post(
        "/auth/kayit",
        json={"kullaniciAdi": "kurnaz", "sifre": "gizli-sifre-1", "rol": "kutuphaneci"},
    )
    assert cevap.status_code == 201
    assert cevap.json()["rol"] == "uye"


def test_kayit_tekrar_kullanici_adi_409(client):
    veri = {"kullaniciAdi": "ayse", "sifre": "gizli-sifre-1"}
    assert client.post("/auth/kayit", json=veri).status_code == 201

    ikinci = client.post("/auth/kayit", json=veri)
    assert ikinci.status_code == 409
    assert ikinci.json()["detail"] == "Bu kullanıcı adı zaten kayıtlı"


def test_kayit_bos_alan_422(client):
    bos_ad = client.post("/auth/kayit", json={"kullaniciAdi": "", "sifre": "gizli-sifre-1"})
    bos_sifre = client.post("/auth/kayit", json={"kullaniciAdi": "ayse", "sifre": ""})
    assert bos_ad.status_code == 422
    assert bos_sifre.status_code == 422


def test_kayit_uzun_sifre_422(client):
    # 73 ASCII harf = 73 bayt; 37 "ç" = 74 bayt (karakter sayısı 72'den az olsa da).
    for sifre in ("a" * 73, "ç" * 37):
        cevap = client.post("/auth/kayit", json={"kullaniciAdi": "uzun", "sifre": sifre})
        assert cevap.status_code == 422


def test_kayit_tam_72_bayt_sifre_201_ve_giris(client):
    # Sınırın tam üstü değil, tam kendisi kabul edilmeli: 72 "a" ve 36 "ç" (72 bayt).
    for kullanici_adi, sifre in (("ascii", "a" * 72), ("turkce", "ç" * 36)):
        kayit = client.post("/auth/kayit", json={"kullaniciAdi": kullanici_adi, "sifre": sifre})
        assert kayit.status_code == 201

        giris = client.post("/auth/token", data={"username": kullanici_adi, "password": sifre})
        assert giris.status_code == 200


def test_giris_basarili_token_doner(client):
    client.post("/auth/kayit", json={"kullaniciAdi": "ayse", "sifre": "gizli-sifre-1"})

    cevap = client.post("/auth/token", data={"username": "ayse", "password": "gizli-sifre-1"})
    assert cevap.status_code == 200
    govde = cevap.json()
    assert govde["token_type"] == "bearer"
    # Ön yüz rolü token'dan okuyacak: payload'da rol olmalı.
    assert token_dogrula(govde["access_token"])["rol"] == "uye"


def test_giris_kutuphaneci_rolu_tokenda(client, _tohum_kullanicilar):
    cevap = client.post(
        "/auth/token", data={"username": "kutuphaneci", "password": "kutuphaneci123"}
    )
    assert cevap.status_code == 200
    assert token_dogrula(cevap.json()["access_token"])["rol"] == "kutuphaneci"


def test_giris_yanlis_sifre_ve_olmayan_kullanici_ayni_401(client):
    client.post("/auth/kayit", json={"kullaniciAdi": "ayse", "sifre": "gizli-sifre-1"})

    yanlis_sifre = client.post("/auth/token", data={"username": "ayse", "password": "yanlis"})
    olmayan = client.post("/auth/token", data={"username": "hayalet", "password": "yanlis"})
    assert yanlis_sifre.status_code == 401
    assert olmayan.status_code == 401
    # Mesaj aynı: hangi kullanıcı adının kayıtlı olduğu anlaşılamaz.
    assert yanlis_sifre.json()["detail"] == olmayan.json()["detail"]


def test_giris_uzun_sifre_401(client):
    client.post("/auth/kayit", json={"kullaniciAdi": "ayse", "sifre": "gizli-sifre-1"})

    cevap = client.post("/auth/token", data={"username": "ayse", "password": "a" * 73})
    assert cevap.status_code == 401
