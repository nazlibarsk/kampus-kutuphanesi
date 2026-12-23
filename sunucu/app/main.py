"""Uygulama giriş noktası: FastAPI nesnesini oluşturur."""

from fastapi import FastAPI

app = FastAPI(
    title="Kampüs Kütüphanesi API",
    version="0.1.0",
)


@app.get("/")
def kok_rota() -> dict[str, str]:
    """Sunucunun çalıştığını gösteren basit karşılama mesajı."""
    return {"mesaj": "Kampüs Kütüphanesi API'sine hoş geldiniz"}
