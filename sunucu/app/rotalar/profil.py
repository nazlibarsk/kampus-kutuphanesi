"""Profil rotaları: üyenin KENDİ profili (ad soyad, öğrenci no, fakülte, bölüm, sınıf, e-posta;
öğrenci no kayıttaki öğrenci numarasıdır, değiştirilemez) ve kendi şifresi.

Yolda kimlik YOK: kimin profili olduğu token'dan gelir; başka bir üyenin profiline
erişecek adres hiç yoktur. Yalnız üye (kütüphaneci 403, tokensiz 401).
"""

from fastapi import APIRouter, Depends

from app.bagimliliklar import get_current_uye, get_depo
from app.depo import Depo
from app.modeller import Profil, ProfilGuncelle, SifreDegistir
from app.orm_modeller import KullaniciDB

router = APIRouter(prefix="/profil", tags=["profil"])


@router.get("", response_model=Profil)
def profil_getir(
    kullanici: KullaniciDB = Depends(get_current_uye),
    depo: Depo = Depends(get_depo),
) -> Profil:
    """Giriş yapan üyenin profili ve `tamam` (bütün alanlar dolu mu)."""
    return depo.profil_getir(kullanici)


@router.put("", response_model=Profil)
def profil_guncelle(
    veri: ProfilGuncelle,
    kullanici: KullaniciDB = Depends(get_current_uye),
    depo: Depo = Depends(get_depo),
) -> Profil:
    """Ad soyad, fakülte, bölüm, sınıf ve e-postayı birlikte günceller; boş bırakılan
    alan silinir. Öğrenci numarası kayıtta yazılır, gövdede gelse de yok sayılır.
    Geçersiz değer (listede olmayan seçenek, fakülteye ait olmayan bölüm dahil) 422."""
    return depo.profil_guncelle(kullanici, veri)


@router.put("/sifre", status_code=204)
def sifre_degistir(
    veri: SifreDegistir,
    kullanici: KullaniciDB = Depends(get_current_uye),
    depo: Depo = Depends(get_depo),
) -> None:
    """Üye kendi şifresini değiştirir: mevcut şifre yanlışsa 400, yeni şifre
    kayıttaki kurala uymazsa 422. Başarıda 204 (gövde yok)."""
    depo.sifre_degistir(kullanici, veri)
