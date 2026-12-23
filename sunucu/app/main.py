"""Uygulama giriş noktası: FastAPI nesnesini oluşturur, tabloları hazırlar."""

from fastapi import FastAPI

from app import orm_modeller  # noqa: F401  (ORM modellerinin Base'e kaydı için)
from app.veritabani import Base, engine

app = FastAPI(
    title="Kampüs Kütüphanesi API",
    version="0.1.0",
)

# Uygulama başlarken, henüz yoksa, tüm tabloları kutuphane.db içinde oluşturur.
# Var olan tabloyu GÜNCELLEMEZ: model değişirse eski kutuphane.db dosyası silinmeli.
Base.metadata.create_all(engine)


@app.get("/")
def kok_rota() -> dict[str, str]:
    """Sunucunun çalıştığını gösteren basit karşılama mesajı."""
    return {"mesaj": "Kampüs Kütüphanesi API'sine hoş geldiniz"}
