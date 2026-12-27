"""Güvenlik başlıkları middleware'i: her cevaba altı başlık ekler (ek puan E3).

Ders kalıbı (hafta12 `guvenlik_basliklari.py`): hazır paket yerine kendi `BaseHTTPMiddleware`
alt sınıfımız; değerler sabit metin.

Ders kodundan tek fark: `/docs` ve `/redoc` sayfalarına Content-Security-Policy EKLENMEZ
(kullanıcının seçimi). FastAPI'nin Swagger/ReDoc sayfası dosyalarını başka bir siteden (CDN)
yükler ve satır içi script çalıştırır; "default-src 'self'" bu sayfayı boş bırakırdı. Öteki
beş başlık orada da eklenir; API cevaplarının hepsinde CSP vardır.

WebSocket (E1): bu middleware yalnız HTTP isteklerine uygulanır, `/ws/bildirimler` el sıkışmasına
dokunmaz. Buradaki CSP API'nin kendi cevapları içindir; ön yüz sayfasının hangi adrese bağlanacağını
(connect-src) sayfanın kendi CSP'si belirler, Vite sayfasında CSP yok. Bu yüzden ws bağlantısı engellenmez.
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

# CSP'siz kalan belge sayfaları (Swagger arayüzü, onun giriş dönüşü ve ReDoc)
CSP_DISI_YOLLAR = ("/docs", "/docs/oauth2-redirect", "/redoc")


class GuvenlikBasliklariMiddleware(BaseHTTPMiddleware):
    """Her cevaba (hata cevapları dahil) güvenlik başlıklarını ekler."""

    async def dispatch(self, request: Request, call_next) -> Response:
        cevap = await call_next(request)

        # Yalnız aynı kaynaktan içerik; hiçbir sayfa bu cevabı çerçeveye gömemez (clickjacking).
        if request.url.path not in CSP_DISI_YOLLAR:
            cevap.headers["Content-Security-Policy"] = (
                "default-src 'self'; script-src 'self'; frame-ancestors 'none'"
            )
        # Tarayıcı içerik türünü tahmin etmesin (MIME sniffing), Content-Type'a uysun.
        cevap.headers["X-Content-Type-Options"] = "nosniff"
        # Eski tarayıcılar için çerçeveye gömme yasağı (frame-ancestors'ın eski karşılığı).
        cevap.headers["X-Frame-Options"] = "DENY"
        # Başka siteye giderken yalnız köken paylaşılır, tam yol (ör. /kitaplar/5) sızmaz.
        cevap.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        # Uygulama konum, kamera, mikrofon kullanmaz: kapalı.
        cevap.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
        # "Bu siteye hep HTTPS ile bağlan" (tarayıcılar HTTP üzerinden gelen bu başlığı yok sayar;
        # yerelde etkisizdir, HTTPS ile yayınlanınca devreye girer).
        cevap.headers["Strict-Transport-Security"] = "max-age=31536000"
        return cevap
