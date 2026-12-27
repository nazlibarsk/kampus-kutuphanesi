"""WebSocket mesajları (E1): `tip` alanı mesajın türünü söyler. KamelModel'den türer, JSON'da camelCase."""

from typing import Literal

from app.modeller import KamelModel


class KimlikMesaji(KamelModel):
    """İstemcinin bağlanınca gönderdiği İLK mesaj. Token adrese (`?token=`) yazılmaz: adres
    tarayıcı geçmişinde ve sunucu kayıtlarında görünür, bu mesaj görünmez."""

    tip: Literal["kimlik"]
    token: str


class BaglandiMesaji(KamelModel):
    """Kimlik doğrulanıp bağlantı kaydedilince sunucunun gönderdiği onay. İstemci yeniden deneme
    sayacını bununla sıfırlar (yalnız soketin açılması token'ın kabul edildiği anlamına gelmez)."""

    tip: Literal["baglandi"] = "baglandi"


class RezervasyonHazirMesaji(KamelModel):
    """Rezervasyonu `hazir`'a geçen öğrenciye (yalnız ona) giden bildirim."""

    tip: Literal["rezervasyon_hazir"] = "rezervasyon_hazir"
    rezervasyon_id: int
    kitap_baslik: str
