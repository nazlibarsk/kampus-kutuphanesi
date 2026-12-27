"""Rezervasyon hazır bildirimi (E1): rotalar Depo işlemi commit'lendikten SONRA bunu çağırır.

Rotalar normal `def`'tir: FastAPI onları ayrı bir iş parçacığında (thread) çalıştırır.
WebSocket'e ise yalnız olay döngüsünden yazılabilir. `anyio.from_thread.run` gönderimi
döngüye bırakır ve bitmesini bekler; böylece iki iş parçacığı aynı bağlantıya aynı anda yazmaz.

Bildirim gönderilemezse (öğrenci bağlı değil, sekme koptu, beklenmeyen hata) işlem yine
başarılıdır: kayıt zaten yazıldı, öğrenci Hesabım'da "Hazır"ı görür. Hata yalnız günlüğe düşer
(token ya da kişisel bilgi yazılmaz).
"""

import logging

import anyio.from_thread

from app.depo import Depo
from app.ws.mesajlar import RezervasyonHazirMesaji
from app.ws.yonetici import yonetici

gunluk = logging.getLogger(__name__)


def hazir_bildir(depo: Depo) -> None:
    """Bu istekte hazır olan her rezervasyonu yalnız sahibine bildirir. Hiçbir zaman hata fırlatmaz."""
    if not depo.yeni_hazirlar:
        return
    # Commit yapıldı, cevap Pydantic nesnesi olarak hazır. Cevap hazırlanırken açılan okuma
    # transaction'ı (SQLite'ta BEGIN IMMEDIATE = yazma kilidi) gönderim boyunca sürmesin diye
    # oturum şimdi kapatılır; get_db'nin istek sonundaki close'u zararsızdır.
    depo.db.close()
    for hazir in depo.yeni_hazirlar:
        if not yonetici.bagli_mi(hazir.kullanici_id):
            continue  # bağlı sekmesi yok: gönderecek bir şey yok
        mesaj = RezervasyonHazirMesaji(
            rezervasyon_id=hazir.rezervasyon_id, kitap_baslik=hazir.kitap_baslik
        ).model_dump(by_alias=True)
        try:
            anyio.from_thread.run(yonetici.kullaniciya_gonder, hazir.kullanici_id, mesaj)
        except Exception:  # noqa: BLE001 (bildirim hatası işlemi bozmasın)
            gunluk.warning("Hazır bildirimi gönderilemedi (rezervasyon %s)", hazir.rezervasyon_id)
