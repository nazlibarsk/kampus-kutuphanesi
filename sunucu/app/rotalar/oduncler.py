"""Ödünç rotaları: ödünç verme, iade alma, listeler.

DİKKAT (ödev §1.7 Adım 3): sabit yollu `/oduncler/benim`, `/oduncler/{odunc_id}`
biçimindeki rotalardan ÖNCE tanımlanır. FastAPI rotaları tanım sırasıyla eşler;
sonra tanımlansaydı "benim" int'e çevrilemeyip 422 dönebilirdi.
"""

from fastapi import APIRouter, Depends, HTTPException

from app.bagimliliklar import get_current_kutuphaneci, get_current_user, get_depo
from app.depo import Depo
from app.modeller import IadeSonucu, Odunc, OduncOlustur
from app.orm_modeller import KullaniciDB
from app.ws.bildirim import hazir_bildir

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
    """Kütüphaneci bir nüshayı bir üyeye ödünç verir (404 / 422 / 409 Depo'dan gelir).
    Üye kendine ayrılan değil başka bir nüshayı aldıysa ayrılan nüsha sıradakine geçer: bildirilir."""
    odunc = depo.odunc_ver(veri)
    hazir_bildir(depo)
    return odunc


@router.post("/{odunc_id}/iade", response_model=IadeSonucu)
def iade_al(
    odunc_id: int,
    _: KullaniciDB = Depends(get_current_kutuphaneci),
    depo: Depo = Depends(get_depo),
) -> IadeSonucu:
    """Kütüphaneci iade alır (200). Olmayan ödünç 404, zaten iade edilmiş 409.
    Kitabı bekleyen varsa nüsha sıradaki ilk kişiye ayrılır; `ayrilanOgrenciNo` onun numarası.
    E1: kayıt commit'lendikten sonra o öğrencinin açık sekmelerine canlı bildirim gider."""
    sonuc = depo.iade_al(odunc_id)
    hazir_bildir(depo)
    return sonuc


@router.post("/{odunc_id}/uzat", response_model=Odunc)
def sure_uzat(
    odunc_id: int,
    kullanici: KullaniciDB = Depends(get_current_user),
    depo: Depo = Depends(get_depo),
) -> Odunc:
    """E5: ödüncün sahibi süresini bir kez 7 gün uzatır (200). Sahiplik kontrolü
    rezervasyon iptali gibi: ödünç yoksa 404, başkasınınsa 403 (kütüphaneci de 403);
    iş kuralları (409) Depo'da."""
    odunc = depo.odunc_getir(odunc_id)
    if odunc is None:
        raise HTTPException(status_code=404, detail="Ödünç bulunamadı")
    if odunc.kullanici_id != kullanici.id:
        raise HTTPException(status_code=403, detail="Bu ödünç sana ait değil")
    return depo.sure_uzat(odunc_id)
