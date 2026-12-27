"""Açık WebSocket bağlantılarını kullanıcı başına tutan bağlantı yöneticisi (E1, ders hafta13 kalıbı).

Ders kodundan fark: bağlantılar etkinliğe göre değil KULLANICIYA göre gruplanır; bildirim yalnız
o öğrencinin bağlantılarına gider. Bir öğrencinin birden çok sekmesi olabilir, hepsi kümededir.

Bağlantılar tek süreçte, bellekte tutulur (hız sınırı sayacı gibi); sunucu yeniden başlarsa
istemciler yeniden bağlanır. Küme yalnız olay döngüsünde değişir (bağlan/ayrıl/gönder);
iş parçacığındaki rotalar göndermeyi `anyio.from_thread` ile döngüye bırakır (`bildirim.py`).
"""

import anyio
from fastapi import WebSocket

# Takılan (ağı kopmuş ama kapanmamış) bir sekme gönderimi uzun süre bekletmesin.
GONDERME_SURESI_SN = 2


class BaglantiYoneticisi:
    """`kullanici_id -> o kullanıcının açık WebSocket kümesi` eşlemesi."""

    def __init__(self) -> None:
        self._baglantilar: dict[int, set[WebSocket]] = {}

    def baglan(self, kullanici_id: int, websocket: WebSocket) -> None:
        """Kimliği doğrulanmış (accept edilmiş) bağlantıyı kümeye ekler."""
        self._baglantilar.setdefault(kullanici_id, set()).add(websocket)

    def ayril(self, kullanici_id: int, websocket: WebSocket) -> None:
        """Bağlantıyı kümeden çıkarır; küme boşalırsa sözlükten de siler."""
        kume = self._baglantilar.get(kullanici_id)
        if kume is None:
            return
        kume.discard(websocket)
        if not kume:
            del self._baglantilar[kullanici_id]

    def bagli_mi(self, kullanici_id: int) -> bool:
        """Kullanıcının açık bir bağlantısı var mı? (Yoksa bildirim hiç denenmez.)"""
        return kullanici_id in self._baglantilar

    async def kullaniciya_gonder(self, kullanici_id: int, mesaj: dict) -> None:
        """Mesajı kullanıcının HER açık bağlantısına (sekmesine) gönderir. Gönderilemeyen
        bağlantı kopuk sayılır ve kümeden çıkarılır; öteki sekmelere gönderim sürer."""
        kume = self._baglantilar.get(kullanici_id)
        if not kume:
            return
        kopuklar: set[WebSocket] = set()
        for baglanti in list(kume):
            try:
                with anyio.fail_after(GONDERME_SURESI_SN):
                    await baglanti.send_json(mesaj)
            except Exception:  # noqa: BLE001 (her gönderim hatası "kopuk" sayılır)
                kopuklar.add(baglanti)
        for baglanti in kopuklar:
            self.ayril(kullanici_id, baglanti)


# Tek örnek: WebSocket uç noktası ve bildirim gönderen rotalar bunu kullanır.
yonetici = BaglantiYoneticisi()
