"""Profil seçenekleri: fakülteler, bölümleri ve sınıflar (girişsiz, yalnız okunur).

Liste `app/akademik.py`'de tek yerde durur; ön yüz kendi kopyasını tutmaz, buradan alır.
"""

from fastapi import APIRouter

from app.akademik import FAKULTELER, SINIFLAR
from app.modeller import Fakulte, ProfilSecenekleri

router = APIRouter(prefix="/secenekler", tags=["secenekler"])


@router.get("", response_model=ProfilSecenekleri)
def secenekleri_getir() -> ProfilSecenekleri:
    """Profilim'deki fakülte, bölüm ve sınıf seçim kutularının listeleri (giriş gerekmez)."""
    return ProfilSecenekleri(
        fakulteler=[Fakulte(ad=ad, bolumler=bolumler) for ad, bolumler in FAKULTELER.items()],
        siniflar=SINIFLAR,
    )
