"""Geçici şifre (yalnız kütüphaneci, yalnız öğrenci hesabına) ve şifre değiştirme
(giriş yapan herkes kendi şifresini, Profilim) testleri.

Geçici şifreyi ön yüz üretir ve gövdede gönderir; sunucu 204 döner, şifreyi geri göndermez.
422 cevapları da gönderilen şifreyi geri yazmaz (`app/hata_isleyici.py`).
"""

GECICI = "Gecici7Sifre"  # 12 karakter: ön yüzün ürettiği uzunluk


def _baslik(token):
    return {"Authorization": f"Bearer {token}"}


def _giris(client, kullanici_adi, sifre):
    """Giriş isteğinin durum kodu (200 ya da 401)."""
    return client.post("/auth/token", data={"username": kullanici_adi, "password": sifre}).status_code


def _gecici(client, token, ogrenci_no, yeni_sifre=GECICI):
    govde = {"ogrenciNo": ogrenci_no, "yeniSifre": yeni_sifre}
    return client.post("/auth/gecici-sifre", json=govde, headers=_baslik(token) if token else {})


# --- Geçici şifre ------------------------------------------------------------


def test_gecici_sifre_tokensiz_401(client, _tohum_kullanicilar):
    assert _gecici(client, None, "260001").status_code == 401
    assert _giris(client, "260001", "uye123") == 200  # şifre değişmedi


def test_gecici_sifre_uye_403(client, uye_token):
    # Üye kendi ya da başkasının şifresini bu yolla yenileyemez.
    assert _gecici(client, uye_token, "260002").status_code == 403
    assert _giris(client, "260002", "uye123") == 200  # şifre değişmedi


def test_gecici_sifre_olmayan_numara_404(client, kutuphaneci_token):
    cevap = _gecici(client, kutuphaneci_token, "999999")
    assert cevap.status_code == 404
    assert cevap.json()["detail"] == "Bu numarayla kayıtlı öğrenci yok"


def test_gecici_sifre_personel_hesabi_sifirlanamaz_404(client, kutuphaneci_token):
    cevap = _gecici(client, kutuphaneci_token, "kutuphaneci@example.com")
    assert cevap.status_code == 404
    assert _giris(client, "kutuphaneci@example.com", "kutuphaneci123") == 200  # şifre değişmedi


def test_gecici_sifre_bos_numara_422(client, kutuphaneci_token):
    assert _gecici(client, kutuphaneci_token, "").status_code == 422


def test_gecici_sifre_basarili_204_govde_bos(client, kutuphaneci_token):
    cevap = _gecici(client, kutuphaneci_token, "260001")
    assert cevap.status_code == 204
    assert cevap.content == b""  # şifre cevapta geri dönmez
    assert GECICI not in cevap.text


def test_gecici_sifre_eski_gecersiz_yenisi_calisir(client, kutuphaneci_token):
    assert _gecici(client, kutuphaneci_token, "260001").status_code == 204
    assert _giris(client, "260001", "uye123") == 401  # eski şifre artık geçersiz
    assert _giris(client, "260001", GECICI) == 200  # geçici şifreyle girer
    assert _giris(client, "260002", "uye123") == 200  # başka öğrenci etkilenmedi


def test_gecici_sifre_kisa_ya_da_uzun_422(client, kutuphaneci_token):
    # 12 karakterden kısa, boş ve 72 bayttan uzun şifre kabul edilmez; şifre değişmez.
    for yeni in ("Kisa7Sifre", "", "a" * 73, "ç" * 37):
        cevap = _gecici(client, kutuphaneci_token, "260001", yeni)
        assert cevap.status_code == 422, yeni
    assert _giris(client, "260001", "uye123") == 200


# --- 422 cevabı gönderilen şifreyi geri yazmaz ------------------------------------


def test_gecici_sifre_422_sifreyi_geri_yazmaz(client, kutuphaneci_token):
    cevap = _gecici(client, kutuphaneci_token, "260001", "Gizli7Kisa")
    assert cevap.status_code == 422
    assert "Gizli7Kisa" not in cevap.text
    # Hata hâlâ hangi alanın yanlış olduğunu söyler.
    assert cevap.json()["detail"][0]["loc"] == ["body", "yeniSifre"]


def test_kayit_422_sifreyi_geri_yazmaz(client, _tohum_kullanicilar):
    # Numara eksik: varsayılan 422 "eksik alan" hatasında gövdenin tamamını (şifre dahil) yazardı.
    cevap = client.post("/auth/kayit", json={"sifre": "gizli-kayit-sifresi"})
    assert cevap.status_code == 422
    assert "gizli-kayit-sifresi" not in cevap.text


def test_sifre_degistir_422_sifreyi_geri_yazmaz(client, uye_token):
    # Mevcut şifre eksik, yeni şifre var: yeni şifre cevapta görünmemeli.
    cevap = client.put("/profil/sifre", json={"yeniSifre": "gizli-yeni-sifre"}, headers=_baslik(uye_token))
    assert cevap.status_code == 422
    assert "gizli-yeni-sifre" not in cevap.text
    # Yeni şifre eksik, mevcut şifre var: mevcut şifre de görünmemeli.
    cevap = client.put("/profil/sifre", json={"mevcutSifre": "uye123"}, headers=_baslik(uye_token))
    assert cevap.status_code == 422
    assert "uye123" not in cevap.text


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
