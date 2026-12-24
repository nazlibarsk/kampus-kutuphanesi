"""Ödünç rotaları: ödünç verme, iade alma, listeler.

DİKKAT (ödev §1.7 Adım 3): sabit yollu `/oduncler/benim`, `/oduncler/{odunc_id}`
biçimindeki rotalardan ÖNCE tanımlanır. FastAPI rotaları tanım sırasıyla eşler;
sonra tanımlansaydı "benim" int'e çevrilemeyip 422 dönebilirdi.
"""

from fastapi import APIRouter, Depends

from app.bagimliliklar import get_current_kutuphaneci, get_current_user, get_depo
from app.depo import Depo
from app.modeller import Odunc, OduncOlustur
from app.orm_modeller import KullaniciDB

router = APIRouter(prefix="/oduncler", tags=["oduncler"])


@router.get("/benim", response_model=list[Odunc])
def oduncler_benim(
    kullanici: KullaniciDB = Depends(get_current_user),
    depo: Depo = Depends(get_depo),
) -> list[Odunc]:
    """Giriş yapan kullanıcının kendi ödünçleri. Kimlik gövdeden değil TOKEN'dan gelir."""
    return depo.odunc_listele(kullanici_id=kullanici.id)


@router.get("", response_model=list[Odunc])
def odunc_liste(
    gecikmis: bool = False,
    _: KullaniciDB = Depends(get_current_kutuphaneci),
    depo: Depo = Depends(get_depo),
) -> list[Odunc]:
    """Kütüphaneci: tüm ödünçler; `?gecikmis=true` ise yalnız gecikmiş olanlar."""
    return depo.odunc_listele(gecikmis=gecikmis)


@router.post("", response_model=Odunc, status_code=201)
def odunc_olustur(
    veri: OduncOlustur,
    _: KullaniciDB = Depends(get_current_kutuphaneci),
    depo: Depo = Depends(get_depo),
) -> Odunc:
    """Kütüphaneci bir nüshayı bir üyeye ödünç verir (404 / 422 / 409 Depo'dan gelir)."""
    return depo.odunc_ver(veri)


@router.post("/{odunc_id}/iade", response_model=Odunc)
def iade_al(
    odunc_id: int,
    _: KullaniciDB = Depends(get_current_kutuphaneci),
    depo: Depo = Depends(get_depo),
) -> Odunc:
    """Kütüphaneci iade alır (200). Olmayan ödünç 404, zaten iade edilmiş 409."""
    return depo.iade_al(odunc_id)
