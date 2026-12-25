"""Nüsha rotaları: barkodla arama, durum güncelleme (rafta/kayıp), silme.

Nüsha ekleme kitaba bağlı olduğu için `rotalar/kitaplar.py`'dedir
(`POST /kitaplar/{kitap_id}/nushalar`).
"""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.bagimliliklar import get_current_kutuphaneci, get_depo
from app.depo import Depo
from app.modeller import Nusha, NushaGuncelle, NushaIslemSonucu
from app.orm_modeller import KullaniciDB

router = APIRouter(prefix="/nushalar", tags=["nushalar"])


@router.get("", response_model=Nusha)
def nusha_barkodla_bul(
    barkod: str = Query(min_length=1),
    _: KullaniciDB = Depends(get_current_kutuphaneci),
    depo: Depo = Depends(get_depo),
) -> Nusha:
    """Ödünç formu için: barkoddan nüshayı bulur (nüsha kimliği `POST /oduncler`'e gider)."""
    nusha = depo.nusha_barkodla_getir(barkod)
    if nusha is None:
        raise HTTPException(status_code=404, detail="Bu barkodla nüsha bulunamadı")
    return nusha


@router.patch("/{nusha_id}", response_model=NushaIslemSonucu)
def nusha_durum_guncelle(
    nusha_id: int,
    veri: NushaGuncelle,
    _: KullaniciDB = Depends(get_current_kutuphaneci),
    depo: Depo = Depends(get_depo),
) -> NushaIslemSonucu:
    """Nüshayı `rafta` ya da `kayip` yapar. Ödünçteki nüsha 409, olmayan nüsha 404.
    Rafa konan nüsha kitabı bekleyen ilk kişiye ayrılır (`ayrilanOgrenciNo`); ayrılmış nüsha
    kayıp yapılırsa o rezervasyon `bekliyor`'a döner."""
    return depo.nusha_durum_guncelle(nusha_id, veri)


@router.delete("/{nusha_id}", status_code=204)
def nusha_sil(
    nusha_id: int,
    _: KullaniciDB = Depends(get_current_kutuphaneci),
    depo: Depo = Depends(get_depo),
) -> None:
    """Nüshayı siler. Ödünçteki nüsha 409, olmayan nüsha 404."""
    depo.nusha_sil(nusha_id)
