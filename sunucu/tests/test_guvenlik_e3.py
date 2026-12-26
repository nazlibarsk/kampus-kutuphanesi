"""Ek puan E3: giriş hız sınırı (IP + kullanıcı adı, dakikada 5 deneme) ve güvenlik başlıkları.

Arama parametresinin uzunluk sınırı (`?q=` en çok 100 karakter) E4 testlerinde:
`tests/test_arama.py`. Sayaç her testte boşalır (`conftest.py` → `_hiz_siniri_sifirla`).
"""

from app import hiz_siniri

CSP = "default-src 'self'; script-src 'self'; frame-ancestors 'none'"


def _giris(client, kullanici_adi, sifre):
    return client.post("/auth/token", data={"username": kullanici_adi, "password": sifre})


# --- Hız sınırı ---------------------------------------------------------------


def test_altinci_yanlis_deneme_429(client, _tohum_kullanicilar):
    for _ in range(5):
        assert _giris(client, "260001", "yanlis").status_code == 401
    cevap = _giris(client, "260001", "yanlis")
    assert cevap.status_code == 429
    assert cevap.json()["detail"] == "Çok fazla deneme yaptın, biraz sonra tekrar dene"
    assert 1 <= int(cevap.headers["retry-after"]) <= 60
    # Sınır dolunca doğru şifre de beklemek zorunda (tahminin sonucu sızmasın)
    assert _giris(client, "260001", "uye123").status_code == 429


def test_hiz_siniri_hesap_basina_baskasi_kilitlenmez(client, _tohum_kullanicilar):
    # Aynı ağdan (aynı IP) başka öğrenci giriş yapabilir: anahtar IP + kullanıcı adı
    for _ in range(6):
        _giris(client, "260001", "yanlis")
    assert _giris(client, "260002", "uye123").status_code == 200
    assert _giris(client, "kutuphaneci@example.com", "kutuphaneci123").status_code == 200


def test_buyuk_harf_ve_bosluk_ayni_sayac(client, _tohum_kullanicilar):
    for kullanici_adi in ("kutuphaneci@example.com", "KUTUPHANECI@example.com", " kutuphaneci@example.com",
                          "Kutuphaneci@Example.com", "kutuphaneci@example.com "):
        assert _giris(client, kullanici_adi, "yanlis").status_code == 401
    assert _giris(client, "kutuphaneci@example.com", "kutuphaneci123").status_code == 429


def test_pencere_dolunca_sayac_sifirlanir(client, _tohum_kullanicilar, monkeypatch):
    simdi = [1000.0]
    monkeypatch.setattr(hiz_siniri.time, "time", lambda: simdi[0])
    for _ in range(5):
        _giris(client, "260001", "yanlis")
    assert _giris(client, "260001", "uye123").status_code == 429
    simdi[0] += 60  # bir dakika geçti
    assert _giris(client, "260001", "uye123").status_code == 200


def test_hiz_siniri_yalniz_giriste(client, _tohum_kullanicilar, kutuphaneci_token):
    # Öteki uç noktalar sınırlanmaz (ders: global middleware her isteği yavaşlatırdı)
    for _ in range(10):
        assert client.get("/kitaplar").status_code == 200


# --- Güvenlik başlıkları ------------------------------------------------------


def _bes_baslik_var(basliklar):
    assert basliklar["x-content-type-options"] == "nosniff"
    assert basliklar["x-frame-options"] == "DENY"
    assert basliklar["referrer-policy"] == "strict-origin-when-cross-origin"
    assert basliklar["permissions-policy"] == "geolocation=(), camera=(), microphone=()"
    assert basliklar["strict-transport-security"] == "max-age=31536000"


def test_tum_guvenlik_basliklari_var(client):
    cevap = client.get("/kitaplar")
    assert cevap.status_code == 200
    assert cevap.headers["content-security-policy"] == CSP
    _bes_baslik_var(cevap.headers)


def test_hata_cevaplarinda_da_basliklar_var(client, _tohum_kullanicilar):
    for cevap in (
        client.get("/kitaplar/999"),  # 404
        client.get("/oduncler/benim"),  # 401
        client.get("/kitaplar", params={"sayfa": 0}),  # 422
    ):
        assert cevap.headers["content-security-policy"] == CSP, cevap.status_code
        _bes_baslik_var(cevap.headers)


def test_docs_sayfasinda_csp_yok_oteki_basliklar_var(client):
    # Swagger arayüzü dosyalarını CDN'den yükler: CSP onu boş bırakırdı (kullanıcının seçimi)
    for yol in ("/docs", "/redoc"):
        cevap = client.get(yol)
        assert cevap.status_code == 200
        assert "content-security-policy" not in cevap.headers, yol
        _bes_baslik_var(cevap.headers)
    # API şeması bir JSON cevabıdır: CSP'li
    assert client.get("/openapi.json").headers["content-security-policy"] == CSP


def test_cors_on_kontrolunde_basliklar_ve_izin(client):
    cevap = client.options(
        "/kitaplar",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
    )
    assert cevap.status_code == 200
    assert cevap.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert cevap.headers["x-frame-options"] == "DENY"
