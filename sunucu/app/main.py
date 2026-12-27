"""Uygulama giriş noktası: FastAPI nesnesini oluşturur, tabloları hazırlar,
router'ları bağlar."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app import orm_modeller  # noqa: F401  (ORM modellerinin Base'e kaydı için)
from app.ayarlar import IZINLI_KOKENLER
from app.guvenlik_basliklari import GuvenlikBasliklariMiddleware
from app.hata_isleyici import dogrulama_hatasi_isleyici
from app.rotalar import (
    auth,
    kitaplar,
    nushalar,
    oduncler,
    okuma,
    okur_ligi,
    profil,
    rezervasyonlar,
    secenekler,
)
from app.veritabani import Base, engine
from app.ws.rotalar import ws_router

app = FastAPI(
    title="Kampüs Kütüphanesi API",
    version="0.1.0",
)

# Uygulama başlarken, henüz yoksa, tüm tabloları kutuphane.db içinde oluşturur.
# Var olan tabloyu GÜNCELLEMEZ: model değişirse eski kutuphane.db dosyası silinmeli.
Base.metadata.create_all(engine)

# 422 cevabı gönderilen değeri (ör. şifreyi) geri yazmasın: yalnız alan, mesaj ve tür döner.
app.add_exception_handler(RequestValidationError, dogrulama_hatasi_isleyici)

# Tarayıcı, Vite sunucusundan (localhost:5173) bu API'ye (8000) gelen isteğin
# cevabını varsayılan olarak JS'e okutmaz (aynı-origin politikası). Bu ayar
# yalnız ön yüzün adresine izin verir; "*" (herkese izin) KULLANILMAZ.
app.add_middleware(
    CORSMiddleware,
    allow_origins=IZINLI_KOKENLER,
    allow_methods=["*"],
    allow_headers=["*"],
)

# E3 (ders hafta12): her cevaba güvenlik başlıkları. Starlette'te SON eklenen middleware en
# dıştadır; CORS'tan sonra eklendiği için CORS'un ürettiği cevaplar (ön kontrol dahil) da
# başlıkları alır.
app.add_middleware(GuvenlikBasliklariMiddleware)


@app.get("/")
def kok_rota() -> dict[str, str]:
    """Sunucunun çalıştığını gösteren basit karşılama mesajı."""
    return {"mesaj": "Kampüs Kütüphanesi API'sine hoş geldin"}


app.include_router(auth.router)
app.include_router(kitaplar.router)
app.include_router(nushalar.router)
app.include_router(oduncler.router)
app.include_router(okuma.router)
app.include_router(okur_ligi.router)
app.include_router(profil.router)
app.include_router(rezervasyonlar.router)
app.include_router(secenekler.router)
app.include_router(ws_router)  # E1: canlı bildirim (WebSocket)
