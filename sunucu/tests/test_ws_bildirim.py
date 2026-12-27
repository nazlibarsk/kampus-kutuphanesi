"""E1 canlı bildirim testleri: `/ws/bildirimler`.

Rezervasyon `hazir` olunca yalnız sahibine kitap adı gider; başkasına gitmez; birden çok sekmeye
gider. Token ilk mesajla gelir: geçersiz, süresi dolmuş ya da hiç gelmeyen token, izinsiz Origin ve
kütüphaneci reddedilir. Bağlı kimse yokken ya da gönderim bozulsa da iade başarılıdır.
"""

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from starlette.websockets import WebSocketDisconnect

from app.ayarlar import get_ayarlar
from app.orm_modeller import RezervasyonDB
from app.ws import rotalar as ws_rotalar
from app.ws.yonetici import yonetici
from tests.test_rezervasyonlar import (
    _baslik,
    _iade_al,
    _oduncteki_kitap,
    _rezervasyon_durumu,
    _rezerve_et,
    _ucuncu_uye,
)

ADRES = "/ws/bildirimler"
KOKEN = {"origin": "http://localhost:5173"}


def _baglan(client, token):
    """Bağlanır, kimliği gönderir ve sunucunun "baglandi" onayını bekler (bağlantı kaydedildi)."""
    baglam = client.websocket_connect(ADRES, headers=KOKEN)
    ws = baglam.__enter__()
    ws.send_json({"tip": "kimlik", "token": token})
    assert ws.receive_json() == {"tip": "baglandi"}
    return baglam, ws


def _bekleyen_kitap(client, kt, uye3_id, *tokenlar, isbn="1", barkod="B1"):
    """Tek nüshası uye3'te olan kitap; verilen üyeler bu sırayla sıraya girer.
    (odunc, [rezervasyonlar]) döner."""
    kitap, _, odunc = _oduncteki_kitap(client, kt, uye3_id, isbn=isbn, barkod=barkod)
    rezler = [_rezerve_et(client, token, kitap["id"]).json() for token in tokenlar]
    return odunc, rezler


def _hazir_mesaji(rez):
    return {"tip": "rezervasyon_hazir", "rezervasyonId": rez["id"], "kitapBaslik": "Tutunamayanlar"}


# --- Doğru kişiye gider ------------------------------------------------------


def test_iade_bildirimi_sahibine_kitap_adiyla_gider(client, kutuphaneci_token, uye_token):
    odunc, (rez,) = _bekleyen_kitap(client, kutuphaneci_token, _ucuncu_uye(client), uye_token)
    baglam, ws = _baglan(client, uye_token)
    try:
        assert _iade_al(client, kutuphaneci_token, odunc["id"]).status_code == 200
        assert ws.receive_json() == _hazir_mesaji(rez)
    finally:
        baglam.__exit__(None, None, None)


def test_bildirim_baskasina_gitmez(client, kutuphaneci_token, uye_token, uye2_token):
    # uye2 bağlı; önce uye1'in rezervasyonu hazır olur (uye2'ye gitmemeli), sonra uye2'ninki.
    # uye2'nin aldığı İLK hazır mesajı kendi rezervasyonu olmalı.
    uye3_id = _ucuncu_uye(client)
    odunc1, (rez1,) = _bekleyen_kitap(client, kutuphaneci_token, uye3_id, uye_token)
    odunc2, (rez2,) = _bekleyen_kitap(client, kutuphaneci_token, uye3_id, uye2_token,
                                      isbn="2", barkod="B2")
    baglam, ws = _baglan(client, uye2_token)
    try:
        _iade_al(client, kutuphaneci_token, odunc1["id"])
        assert _rezervasyon_durumu(client, uye_token, rez1["id"]) == "hazir"
        _iade_al(client, kutuphaneci_token, odunc2["id"])
        assert ws.receive_json() == _hazir_mesaji(rez2)
    finally:
        baglam.__exit__(None, None, None)


def test_birden_cok_sekmenin_hepsine_gider(client, kutuphaneci_token, uye_token):
    odunc, (rez,) = _bekleyen_kitap(client, kutuphaneci_token, _ucuncu_uye(client), uye_token)
    baglam1, ws1 = _baglan(client, uye_token)
    baglam2, ws2 = _baglan(client, uye_token)
    try:
        _iade_al(client, kutuphaneci_token, odunc["id"])
        assert ws1.receive_json() == _hazir_mesaji(rez)
        assert ws2.receive_json() == _hazir_mesaji(rez)
    finally:
        baglam2.__exit__(None, None, None)
        baglam1.__exit__(None, None, None)


def test_hazir_iptal_edilince_siradakine_bildirim(client, kutuphaneci_token, uye_token,
                                                  uye2_token):
    # İadenin dışındaki yol: hazır rezervasyon iptal edilince nüsha sıradakine (uye2) geçer.
    odunc, (rez1, rez2) = _bekleyen_kitap(client, kutuphaneci_token, _ucuncu_uye(client),
                                          uye_token, uye2_token)
    _iade_al(client, kutuphaneci_token, odunc["id"])
    baglam, ws = _baglan(client, uye2_token)
    try:
        cevap = client.delete(f"/rezervasyonlar/{rez1['id']}", headers=_baslik(uye_token))
        assert cevap.status_code == 204
        assert ws.receive_json() == _hazir_mesaji(rez2)
    finally:
        baglam.__exit__(None, None, None)


# --- Reddedilen bağlantılar --------------------------------------------------


def _kapanis_kodu(client, ilk_mesaj):
    with client.websocket_connect(ADRES, headers=KOKEN) as ws:
        if ilk_mesaj is not None:
            ws.send_json(ilk_mesaj)
        with pytest.raises(WebSocketDisconnect) as hata:
            ws.receive_json()
    return hata.value.code


def test_gecersiz_token_4401(client, _tohum_kullanicilar):
    assert _kapanis_kodu(client, {"tip": "kimlik", "token": "gecersiz-bir-token"}) == 4401


def test_suresi_dolmus_token_4401(client, _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    ayarlar = get_ayarlar()
    eski = jwt.encode(
        {"sub": str(uye1.id), "rol": "uye", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        ayarlar.secret_key, algorithm=ayarlar.algorithm,
    )
    assert _kapanis_kodu(client, {"tip": "kimlik", "token": eski}) == 4401


def test_bozuk_ilk_mesaj_4401(client, _tohum_kullanicilar):
    assert _kapanis_kodu(client, {"tip": "baska", "token": "x"}) == 4401


def test_kimlik_gelmezse_kapanir(client, _tohum_kullanicilar, monkeypatch):
    monkeypatch.setattr(ws_rotalar, "KIMLIK_BEKLEME_SN", 0.2)
    assert _kapanis_kodu(client, None) == 4401


def test_kutuphaneci_4403(client, kutuphaneci_token):
    assert _kapanis_kodu(client, {"tip": "kimlik", "token": kutuphaneci_token}) == 4403


def test_izinsiz_origin_reddedilir(client, uye_token):
    with pytest.raises(WebSocketDisconnect) as hata:
        with client.websocket_connect(ADRES, headers={"origin": "http://kotu.example"}):
            pass
    assert hata.value.code == 1008


def test_origin_yoksa_reddedilir(client, uye_token):
    with pytest.raises(WebSocketDisconnect) as hata:
        with client.websocket_connect(ADRES):
            pass
    assert hata.value.code == 1008


def test_token_suresi_bitince_baglanti_kapanir(client, _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    ayarlar = get_ayarlar()
    kisa = jwt.encode(
        {"sub": str(uye1.id), "rol": "uye", "exp": datetime.now(timezone.utc) + timedelta(seconds=1)},
        ayarlar.secret_key, algorithm=ayarlar.algorithm,
    )
    baglam, ws = _baglan(client, kisa)
    try:
        with pytest.raises(WebSocketDisconnect) as hata:
            ws.receive_json()
        assert hata.value.code == 4401
    finally:
        baglam.__exit__(None, None, None)
    assert not yonetici.bagli_mi(uye1.id)


# --- Bildirim olmasa da işlem başarılı --------------------------------------


def test_bagli_kimse_yokken_iade_calisir(client, kutuphaneci_token, uye_token):
    odunc, (rez,) = _bekleyen_kitap(client, kutuphaneci_token, _ucuncu_uye(client), uye_token)
    cevap = _iade_al(client, kutuphaneci_token, odunc["id"])
    assert cevap.status_code == 200
    assert cevap.json()["ayrilanOgrenciNo"] == "260001"
    assert _rezervasyon_durumu(client, uye_token, rez["id"]) == "hazir"


def test_gonderim_bozulsa_da_iade_basarili(client, kutuphaneci_token, uye_token, monkeypatch):
    odunc, (rez,) = _bekleyen_kitap(client, kutuphaneci_token, _ucuncu_uye(client), uye_token)

    async def bozuk_gonder(kullanici_id, mesaj):
        raise RuntimeError("bağlantı koptu")

    baglam, _ = _baglan(client, uye_token)
    try:
        monkeypatch.setattr(yonetici, "kullaniciya_gonder", bozuk_gonder)
        cevap = _iade_al(client, kutuphaneci_token, odunc["id"])
        assert cevap.status_code == 200
        assert _rezervasyon_durumu(client, uye_token, rez["id"]) == "hazir"
    finally:
        baglam.__exit__(None, None, None)


def test_bildirim_kayittan_sonra_gider(client, kutuphaneci_token, uye_token,
                                       test_db_session_fabrikasi, monkeypatch):
    # Gönderim anında veritabanına AYRI bir oturumla bakılır: rezervasyon orada zaten hazır
    # olmalı (önce commit, sonra bildirim).
    odunc, (rez,) = _bekleyen_kitap(client, kutuphaneci_token, _ucuncu_uye(client), uye_token)
    gonderimde_durum = []
    asil_gonder = yonetici.kullaniciya_gonder

    async def izleyen_gonder(kullanici_id, mesaj):
        db = test_db_session_fabrikasi()
        try:
            gonderimde_durum.append(db.get(RezervasyonDB, rez["id"]).durum)
        finally:
            db.close()
        await asil_gonder(kullanici_id, mesaj)

    baglam, ws = _baglan(client, uye_token)
    try:
        monkeypatch.setattr(yonetici, "kullaniciya_gonder", izleyen_gonder)
        _iade_al(client, kutuphaneci_token, odunc["id"])
        assert ws.receive_json() == _hazir_mesaji(rez)
    finally:
        baglam.__exit__(None, None, None)
    assert gonderimde_durum == ["hazir"]
