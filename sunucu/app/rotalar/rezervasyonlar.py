"""Rezervasyon rotaları: rezervasyon yapma, kendi rezervasyonlarını görme, iptal.

`/rezervasyonlar/benim` sabit yollu olduğu için `/{rez_id}` rotasından ÖNCE tanımlanır.
"""

from fastapi import APIRouter, Depends, HTTPException

from app.bagimliliklar import get_current_kutuphaneci, get_current_user, get_current_uye, get_depo
from app.depo import Depo
from app.modeller import Rezervasyon, RezervasyonOlustur
from app.orm_modeller import KullaniciDB
from app.ws.bildirim import hazir_bildir

router = APIRouter(prefix="/rezervasyonlar", tags=["rezervasyonlar"])


@router.get("", response_model=list[Rezervasyon])
def rezervasyonlar_aktif(
    _: KullaniciDB = Depends(get_current_kutuphaneci),
    depo: Depo = Depends(get_depo),
) -> list[Rezervasyon]:
    """Yalnız kütüphaneci, yalnız okur (panelin "Takip" sekmesi): bütün `bekliyor`/`hazir`
    rezervasyonlar, sıra kuralıyla (önce gelen önde). Ödevin uç nokta tablosunda yok, ek uç nokta."""
    return depo.aktif_rezervasyonlar_listele()


@router.get("/benim", response_model=list[Rezervasyon])
def rezervasyonlar_benim(
    kullanici: KullaniciDB = Depends(get_current_user),
    depo: Depo = Depends(get_depo),
) -> list[Rezervasyon]:
    """Giriş yapan kullanıcının kendi rezervasyonları (geçmiş dahil). Kimlik TOKEN'dan gelir."""
    return depo.rezervasyon_listele(kullanici_id=kullanici.id)


@router.post("", response_model=Rezervasyon, status_code=201)
def rezervasyon_olustur(
    veri: RezervasyonOlustur,
    kullanici: KullaniciDB = Depends(get_current_uye),
    depo: Depo = Depends(get_depo),
) -> Rezervasyon:
    """Yalnız üye (kütüphaneci 403). Gövdede yalnız `kitapId`; kimin adına olduğu token'dan."""
    return depo.rezervasyon_ekle(veri, kullanici_id=kullanici.id)


@router.delete("/{rez_id}", status_code=204)
def rezervasyon_iptal(
    rez_id: int,
    kullanici: KullaniciDB = Depends(get_current_user),
    depo: Depo = Depends(get_depo),
) -> None:
    """Sahiplik kontrolü (ders kodundaki `bilet_iptal` gibi): rezervasyon yoksa 404,
    başkasınınsa 403 (rol fark etmez, kütüphaneci de 403 alır), zaten kapanmışsa 409."""
    rezervasyon = depo.rezervasyon_getir(rez_id)
    if rezervasyon is None:
        raise HTTPException(status_code=404, detail="Rezervasyon bulunamadı")
    if rezervasyon.kullanici_id != kullanici.id:
        raise HTTPException(status_code=403, detail="Bu rezervasyon sana ait değil")
    depo.rezervasyon_iptal_et(rez_id)
    # Hazır rezervasyon iptal edildiyse nüsha sıradakine geçti: ona bildirilir.
    hazir_bildir(depo)
