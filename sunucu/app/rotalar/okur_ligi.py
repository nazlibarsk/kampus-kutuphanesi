"""Okur Ligi rotaları (yalnız öğrenci; kütüphaneci 403, tokensiz 401).

Sıralama saklanmaz, her istekte ödünç kayıtlarından hesaplanır (Depo + app/okur_ligi.py).
Cevapta yalnız görünen ad ("Elif K.") ve kitap sayısı var: öğrenci no, bölüm, e-posta
ve kitap adları dönmez. Katılmayan öğrenci hiç görünmez.
"""

from fastapi import APIRouter, Depends

from app.bagimliliklar import get_current_uye, get_depo
from app.depo import Depo
from app.modeller import OkurLigi, OkurLigiKatilim
from app.orm_modeller import KullaniciDB

router = APIRouter(prefix="/okur-ligi", tags=["okur-ligi"])


@router.get("", response_model=OkurLigi)
def okur_ligi_getir(
    kullanici: KullaniciDB = Depends(get_current_uye),
    depo: Depo = Depends(get_depo),
) -> OkurLigi:
    """Bu ayın sıralaması (ilk 10, dışındaysam kendi satırım), ilk 3 için kaç kitap
    gerektiği ve geçen ayın ilk 3'ü ("Ayın Okuru"). Ay sınırı Türkiye saatine göre."""
    return depo.okur_ligi(kullanici)


@router.put("/katilim", response_model=OkurLigi)
def okur_ligi_katilim(
    veri: OkurLigiKatilim,
    kullanici: KullaniciDB = Depends(get_current_uye),
    depo: Depo = Depends(get_depo),
) -> OkurLigi:
    """Sıralamaya katıl (`katiliyor: true`) ya da çık (`false`). Katılmak için profil
    tam olmalı, değilse 409. Cevap güncel lig."""
    return depo.okur_ligi_katilim(kullanici, veri.katiliyor)
