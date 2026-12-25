"""Geçici şifre (yalnız kütüphaneci, yalnız öğrenci hesabına) ve şifre değiştirme
(giriş yapan herkes kendi şifresini, Profilim) testleri."""

from app.guvenlik import GECICI_SIFRE_HARFLERI


def _baslik(token):
    return {"Authorization": f"Bearer {token}"}


def _giris(client, kullanici_adi, sifre):
    """Giriş isteğinin durum kodu (200 ya da 401)."""
    return client.post("/auth/token", data={"username": kullanici_adi, "password": sifre}).status_code


# --- Geçici şifre ------------------------------------------------------------


def test_gecici_sifre_tokensiz_401(client, _tohum_kullanicilar):
    cevap = client.post("/auth/gecici-sifre", json={"ogrenciNo": "260001"})
    assert cevap.status_code == 401


def test_gecici_sifre_uye_403(client, uye_token):
    # Üye kendi ya da başkasının şifresini bu yolla yenileyemez.
    cevap = client.post("/auth/gecici-sifre", json={"ogrenciNo": "260002"}, headers=_baslik(uye_token))
    assert cevap.status_code == 403
    assert _giris(client, "260002", "uye123") == 200  # şifre değişmedi


def test_gecici_sifre_olmayan_numara_404(client, kutuphaneci_token):
    cevap = client.post("/auth/gecici-sifre", json={"ogrenciNo": "999999"}, headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 404
    assert cevap.json()["detail"] == "Bu numarayla kayıtlı öğrenci yok"


def test_gecici_sifre_personel_hesabi_sifirlanamaz_404(client, kutuphaneci_token):
    cevap = client.post(
        "/auth/gecici-sifre", json={"ogrenciNo": "kutuphaneci@example.com"}, headers=_baslik(kutuphaneci_token)
    )
    assert cevap.status_code == 404
    assert _giris(client, "kutuphaneci@example.com", "kutuphaneci123") == 200  # şifre değişmedi


def test_gecici_sifre_bos_numara_422(client, kutuphaneci_token):
    cevap = client.post("/auth/gecici-sifre", json={"ogrenciNo": ""}, headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 422


def test_gecici_sifre_calisir_eski_sifre_gecersiz(client, kutuphaneci_token):
    cevap = client.post("/auth/gecici-sifre", json={"ogrenciNo": "260001"}, headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 200
    govde = cevap.json()
    assert govde["ogrenciNo"] == "260001"
    gecici = govde["geciciSifre"]
    assert len(gecici) >= 10
    assert all(harf in GECICI_SIFRE_HARFLERI for harf in gecici)
    # Cevap önbelleğe alınmaz (içinde şifre var).
    assert cevap.headers["cache-control"] == "no-store"

    assert _giris(client, "260001", "uye123") == 401  # eski şifre artık geçersiz
    assert _giris(client, "260001", gecici) == 200  # geçici şifreyle girer
    assert _giris(client, "260002", "uye123") == 200  # başka öğrenci etkilenmedi


def test_gecici_sifre_her_seferinde_yeni(client, kutuphaneci_token):
    # İkinci yenilemede yeni şifre üretilir; birincisi artık çalışmaz.
    birinci = client.post("/auth/gecici-sifre", json={"ogrenciNo": "260001"}, headers=_baslik(kutuphaneci_token))
    ikinci = client.post("/auth/gecici-sifre", json={"ogrenciNo": "260001"}, headers=_baslik(kutuphaneci_token))
    sifre1, sifre2 = birinci.json()["geciciSifre"], ikinci.json()["geciciSifre"]
    assert sifre1 != sifre2
    assert _giris(client, "260001", sifre1) == 401
    assert _giris(client, "260001", sifre2) == 200


# --- Şifre değiştirme -----------------------------------------------------------


def test_sifre_degistir_basarili_204(client, uye_token):
    cevap = client.put(
        "/profil/sifre", json={"mevcutSifre": "uye123", "yeniSifre": "yeni-sifre-1"}, headers=_baslik(uye_token)
    )
    assert cevap.status_code == 204
    assert _giris(client, "260001", "uye123") == 401
    assert _giris(client, "260001", "yeni-sifre-1") == 200


def test_sifre_degistir_yanlis_mevcut_sifre_400(client, uye_token):
    cevap = client.put(
        "/profil/sifre", json={"mevcutSifre": "yanlis", "yeniSifre": "yeni-sifre-1"}, headers=_baslik(uye_token)
    )
    assert cevap.status_code == 400
    assert cevap.json()["detail"] == "Mevcut şifre hatalı"
    assert _giris(client, "260001", "uye123") == 200  # şifre değişmedi


def test_sifre_degistir_kurallar_kayittakiyle_ayni_422(client, uye_token):
    # Boş yeni şifre ve 72 bayttan uzun yeni şifre kabul edilmez; şifre değişmez.
    for yeni in ("", "a" * 73, "ç" * 37):
        cevap = client.put(
            "/profil/sifre", json={"mevcutSifre": "uye123", "yeniSifre": yeni}, headers=_baslik(uye_token)
        )
        assert cevap.status_code == 422, yeni
    assert _giris(client, "260001", "uye123") == 200


def test_sifre_degistir_tokensiz_401(client, _tohum_kullanicilar):
    govde = {"mevcutSifre": "kutuphaneci123", "yeniSifre": "yeni-sifre-1"}
    assert client.put("/profil/sifre", json=govde).status_code == 401


def test_kutuphaneci_kendi_sifresini_degistirir(client, kutuphaneci_token):
    govde = {"mevcutSifre": "kutuphaneci123", "yeniSifre": "yeni-sifre-1"}
    cevap = client.put("/profil/sifre", json=govde, headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 204
    assert _giris(client, "kutuphaneci@example.com", "kutuphaneci123") == 401
    assert _giris(client, "kutuphaneci@example.com", "yeni-sifre-1") == 200
    # Öğrencilerin şifresi değişmedi
    assert _giris(client, "260001", "uye123") == 200


def test_kutuphaneci_mevcut_sifre_yanlissa_400(client, kutuphaneci_token):
    govde = {"mevcutSifre": "yanlis", "yeniSifre": "yeni-sifre-1"}
    cevap = client.put("/profil/sifre", json=govde, headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 400
    assert _giris(client, "kutuphaneci@example.com", "kutuphaneci123") == 200
