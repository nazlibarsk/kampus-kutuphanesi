"""Nüsha rotaları: barkodla arama, barkod düzeltme ve durum güncelleme (rafta/kayıp), silme.

Nüsha ekleme kitaba bağlı olduğu için `rotalar/kitaplar.py`'dedir
(`POST /kitaplar/{kitap_id}/nushalar`).
"""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.bagimliliklar import get_current_kutuphaneci, get_depo
from app.depo import Depo
from app.modeller import Nusha, NushaGuncelle, NushaIslemSonucu, barkod_temizle
from app.orm_modeller import KullaniciDB
from app.ws.bildirim import hazir_bildir

router = APIRouter(prefix="/nushalar", tags=["nushalar"])


@router.get("", response_model=Nusha)
def nusha_barkodla_bul(
    barkod: str = Query(min_length=1),
    _: KullaniciDB = Depends(get_current_kutuphaneci),
    depo: Depo = Depends(get_depo),
) -> Nusha:
    """Ödünç formu için: barkoddan nüshayı bulur (nüsha kimliği `POST /oduncler`'e gider).
    Barkod kayıttaki gibi temizlenir: "b006-1 " de B006-1'i bulur."""
    nusha = depo.nusha_barkodla_getir(str(barkod_temizle(barkod)))
    if nusha is None:
        raise HTTPException(status_code=404, detail="Bu barkodla nüsha bulunamadı")
    return nusha


@router.patch("/{nusha_id}", response_model=NushaIslemSonucu)
def nusha_guncelle(
    nusha_id: int,
    veri: NushaGuncelle,
    _: KullaniciDB = Depends(get_current_kutuphaneci),
    depo: Depo = Depends(get_depo),
) -> NushaIslemSonucu:
    """Nüshanın barkodunu düzeltir ve/veya onu `rafta` ya da `kayip` yapar (§1.1 "düzenler").
    Barkod ödünçteki ve ayrılmış nüshada da düzeltilir (kayıtlar nüsha kimliğine bağlı);
    başka nüshanın barkodu 409. Ödünçteki nüshanın durumu 409, olmayan nüsha 404. Rafa konan nüsha kitabı bekleyen ilk kişiye ayrılır (`ayrilanOgrenciNo`);
    ayrılmış nüsha kayıp yapılırsa o rezervasyon `bekliyor`'a döner, kitabın boş bir nüshası
    varsa sıradakine ayrılır (`ayrilanOgrenciNo`, `ayrilanBarkod`). Ayrılan öğrenciye bildirim gider."""
    sonuc = depo.nusha_guncelle(nusha_id, veri)
    hazir_bildir(depo)
    return sonuc


@router.delete("/{nusha_id}", status_code=204)
def nusha_sil(
    nusha_id: int,
    _: KullaniciDB = Depends(get_current_kutuphaneci),
    depo: Depo = Depends(get_depo),
) -> None:
    """Geçmişi olmayan nüshayı siler. Ödünçteki ya da ödünç/rezervasyon kaydı olan nüsha 409
    (kayıt silinmez, Z4), olmayan nüsha 404."""
    depo.nusha_sil(nusha_id)
