"""Uygulama ayarları: `.env` dosyasından tip doğrulamalı okuma.

Gizli değerler (SECRET_KEY) koda yazılmaz, `.env` dosyasından okunur.
`.env` git'e girmez; depoda yalnızca `.env.example` bulunur.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

# Ön yüzün adresi (Vite). CORS ve WebSocket'in Origin denetimi aynı listeyi kullanır; "*" yok.
IZINLI_KOKENLER = ["http://localhost:5173"]


class Ayarlar(BaseSettings):
    """`.env` dosyasından (yoksa ortam değişkenlerinden) okunan ayarlar."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    # Testler bunu VERITABANI_YOLU ortam değişkeniyle ":memory:" yapar;
    # böylece gerçek kutuphane.db'ye hiç dokunulmaz (ders: hafta14).
    veritabani_yolu: str = "kutuphane.db"
    # Giriş hız sınırı (E3, ders hafta12): aynı IP + kullanıcı adıyla pencere başına en çok bu kadar deneme
    hiz_siniri_max_deneme: int = 5
    hiz_siniri_pencere_saniye: int = 60


@lru_cache
def get_ayarlar() -> Ayarlar:
    """Ayarları bir kez oluşturur ve önbellekte tutar."""
    return Ayarlar()
