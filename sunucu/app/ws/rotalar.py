"""WebSocket uç noktası (E1, ders hafta13 kalıbı): `/ws/bildirimler`.

Akış:
1. Origin denetimi: tarayıcı WebSocket'te CORS uygulamaz, her site bağlanmayı deneyebilir.
   Origin izinli listede değilse bağlantı kabul edilmeden kapatılır (el sıkışma 403 alır).
2. Kabul, sonra İLK mesaj beklenir: `{"tip": "kimlik", "token": "..."}`. Token adrese yazılmaz.
   KIMLIK_BEKLEME_SN içinde gelmezse, biçimi bozuksa, token geçersiz ya da süresi dolmuşsa
   bağlantı 4401 ile kapanır. Kullanıcı yoksa ya da üye değilse 4403 (bildirim yalnız üyeye).
3. Bağlantı yöneticiye eklenir, istemciye `{"tip": "baglandi"}` gider ve bağlantı token'ın süresi bitene kadar açık tutulur; süre bitince 4401
   ile kapanır (istemci yeniden giriş yapınca yeni token'la bağlanır).

4000-4999 kapanış kodları uygulamaya ayrılmıştır: 4401 / 4403, HTTP 401 / 403'ün karşılığı.
"""

import time

import anyio
import jwt
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.ayarlar import IZINLI_KOKENLER
from app.guvenlik import token_dogrula
from app.orm_modeller import KullaniciDB
from app.veritabani import get_db
from app.ws.mesajlar import BaglandiMesaji, KimlikMesaji
from app.ws.yonetici import yonetici

ws_router = APIRouter()

KIMLIK_BEKLEME_SN = 5  # kimlik mesajı bu sürede gelmezse bağlantı kapanır
KAPAT_YETKISIZ = 4401
KAPAT_YASAK = 4403
KAPAT_POLITIKA = 1008  # standart kod: "politika ihlali" (izinsiz Origin)


def _uye_mi(db: Session, kullanici_id: int) -> bool:
    """Kullanıcı var ve rolü `uye` mi? Oturum hemen kapatılır: SQLite'ta her transaction
    BEGIN IMMEDIATE ile yazma kilidi alır, uzun süre açık kalan bağlantı kilidi tutmasın."""
    try:
        kullanici = db.get(KullaniciDB, kullanici_id)
        return kullanici is not None and kullanici.rol == "uye"
    finally:
        db.close()


async def _kimligi_bekle(websocket: WebSocket, db: Session) -> tuple[int, float] | None:
    """İlk mesajı bekler ve token'ı doğrular. Geçerliyse (kullanıcı kimliği, token bitiş zamanı)
    döner; değilse bağlantıyı kapatır ve None döner."""
    try:
        with anyio.fail_after(KIMLIK_BEKLEME_SN):
            ilk_mesaj = await websocket.receive_json()
        kimlik = KimlikMesaji.model_validate(ilk_mesaj)
        payload = token_dogrula(kimlik.token)  # imza ve süre (exp) burada denetlenir
        kullanici_id = int(payload["sub"])
        bitis = float(payload["exp"])
    except WebSocketDisconnect:
        return None
    except (TimeoutError, ValidationError, jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        # ValueError bozuk JSON'u da kapsar; TimeoutError kimlik mesajı gelmedi demektir.
        await websocket.close(code=KAPAT_YETKISIZ)
        return None
    # Veritabanı okuması iş parçacığında: olay döngüsü (öteki bağlantılar) beklemesin.
    if not await run_in_threadpool(_uye_mi, db, kullanici_id):
        await websocket.close(code=KAPAT_YASAK)
        return None
    return kullanici_id, bitis


@ws_router.websocket("/ws/bildirimler")
async def bildirim_websocket(websocket: WebSocket, db: Session = Depends(get_db)) -> None:
    """Giriş yapmış üyenin canlı bildirim bağlantısı. İstemci kimlikten sonra mesaj göndermez;
    döngü yalnız kopmayı (WebSocketDisconnect) yakalamak için bekler."""
    if websocket.headers.get("origin") not in IZINLI_KOKENLER:
        await websocket.close(code=KAPAT_POLITIKA)
        return
    await websocket.accept()
    kimlik = await _kimligi_bekle(websocket, db)
    if kimlik is None:
        return
    kullanici_id, bitis = kimlik

    yonetici.baglan(kullanici_id, websocket)
    try:
        await websocket.send_json(BaglandiMesaji().model_dump(by_alias=True))
        # Token'ın süresi bitince döngü kesilir (move_on_after) ve bağlantı kapatılır.
        with anyio.move_on_after(max(bitis - time.time(), 0)):
            while True:
                await websocket.receive_text()
        await websocket.close(code=KAPAT_YETKISIZ)
    except WebSocketDisconnect:
        pass
    finally:
        yonetici.ayril(kullanici_id, websocket)
