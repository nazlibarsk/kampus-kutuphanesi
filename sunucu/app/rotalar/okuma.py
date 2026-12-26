"""Okuma hedefi ve rozetler (Hesabım'daki iki kart). Yalnız öğrenci, yalnız kendi bilgisi:
tokensiz 401, kütüphaneci 403; yolda kimlik yok, öğrenci token'dan gelir.

Hiçbir şey saklanmaz (hedef dışında): bu ay okunan sayısı Okur Ligi'nin sayım kuralıyla,
rozetler ödünç kayıtlarından her istekte hesaplanır (Depo + app/rozetler.py).
Ödevin uç nokta tablosunda yok, ek uç noktalar.
"""

from fastapi import APIRouter, Depends

from app.bagimliliklar import get_current_uye, get_depo
from app.depo import Depo
from app.modeller import AylikHedef, OkumaOzeti
from app.orm_modeller import KullaniciDB

router = APIRouter(prefix="/okuma", tags=["okuma"])


@router.get("", response_model=OkumaOzeti)
def okuma_ozeti(
    kullanici: KullaniciDB = Depends(get_current_uye),
    depo: Depo = Depends(get_depo),
) -> OkumaOzeti:
    """Bu ayın okuma hedefi (boş olabilir) ve okunan sayısı, ayın kalan günü, dört rozet
    (kazanıldı mı, şu anki sayı, gereken sayı). Ay sınırı Türkiye saatine göre."""
    return depo.okuma_ozeti(kullanici)


@router.put("/hedef", response_model=OkumaOzeti)
def aylik_hedef_guncelle(
    veri: AylikHedef,
    kullanici: KullaniciDB = Depends(get_current_uye),
    depo: Depo = Depends(get_depo),
) -> OkumaOzeti:
    """Aylık hedefi koy ya da değiştir (`aylikHedef`: 1-20), `null` ile kaldır. Hedef her ay
    geçerlidir. Sınır dışı ya da alan yoksa 422. Cevap güncel özet."""
    return depo.aylik_hedef_guncelle(kullanici, veri)
