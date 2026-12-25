"""Profil rotaları: giriş yapan kişinin KENDİ profili ve kendi şifresi.

Üye: ad soyad, öğrenci no, fakülte, bölüm, sınıf, e-posta (öğrenci no kayıttaki öğrenci
numarasıdır, değiştirilemez). Kütüphaneci: yalnız ad soyad; öğrenciye ait alanlar boş kalır.

Yolda kimlik YOK: kimin profili olduğu token'dan gelir; başka birinin profiline
erişecek adres hiç yoktur. Giriş gerekli (tokensiz 401), rol fark etmez.
"""

from fastapi import APIRouter, Depends

from app.bagimliliklar import get_current_user, get_depo
from app.depo import Depo
from app.modeller import Profil, ProfilGuncelle, SifreDegistir
from app.orm_modeller import KullaniciDB

router = APIRouter(prefix="/profil", tags=["profil"])


@router.get("", response_model=Profil)
def profil_getir(
    kullanici: KullaniciDB = Depends(get_current_user),
    depo: Depo = Depends(get_depo),
) -> Profil:
    """Giriş yapan kişinin profili ve `tamam` (üyede bütün alanlar dolu mu;
    kütüphanecide her zaman true)."""
    return depo.profil_getir(kullanici)


@router.put("", response_model=Profil)
def profil_guncelle(
    veri: ProfilGuncelle,
    kullanici: KullaniciDB = Depends(get_current_user),
    depo: Depo = Depends(get_depo),
) -> Profil:
    """Üye: ad soyad, fakülte, bölüm, sınıf ve e-postayı birlikte günceller; boş bırakılan
    alan silinir. Öğrenci numarası kayıtta yazılır, gövdede gelse de yok sayılır.
    Kütüphaneci: yalnız ad soyad değişir, diğer alanlar yok sayılır.
    Geçersiz değer (listede olmayan seçenek, fakülteye ait olmayan bölüm dahil) 422."""
    return depo.profil_guncelle(kullanici, veri)


@router.put("/sifre", status_code=204)
def sifre_degistir(
    veri: SifreDegistir,
    kullanici: KullaniciDB = Depends(get_current_user),
    depo: Depo = Depends(get_depo),
) -> None:
    """Giriş yapan kişi kendi şifresini değiştirir: mevcut şifre yanlışsa 400, yeni şifre
    kayıttaki kurala uymazsa 422. Başarıda 204 (gövde yok)."""
    depo.sifre_degistir(kullanici, veri)
