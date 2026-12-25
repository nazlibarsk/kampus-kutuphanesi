"""Kayıt, giriş ve geçici şifre rotaları."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.bagimliliklar import get_current_kutuphaneci
from app.guvenlik import (
    gecici_sifre_uret,
    sifre_cok_uzun_mu,
    sifre_dogrula,
    sifre_ozetle,
    token_uret,
)
from app.modeller import GeciciSifre, GeciciSifreIstegi, Kullanici, KullaniciKayit, Token
from app.orm_modeller import KullaniciDB
from app.veritabani import get_db

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/kayit", response_model=Kullanici, status_code=201)
def auth_kayit(veri: KullaniciKayit, db: Session = Depends(get_db)) -> Kullanici:
    """Yeni üye kaydı: öğrenci, öğrenci numarasıyla kaydolur, örnek 260003.

    `kullaniciAdi` öğrenci numarasıdır (6 rakam, 0 ile başlamaz; uymazsa 422). Rol her zaman
    `uye`dir; kütüphaneci tohum verisiyle oluşur. Numara profildeki öğrenci
    numarasına da yazılır. Numara zaten varsa veritabanının UNIQUE kısıtı
    `IntegrityError` fırlatır; bu 409'a çevrilir.
    """
    if sifre_cok_uzun_mu(veri.sifre):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Şifre en fazla 72 bayt olabilir",
        )

    kullanici_db = KullaniciDB(
        kullanici_adi=veri.kullanici_adi,
        sifre_ozeti=sifre_ozetle(veri.sifre),
        rol="uye",
        olusturma_zamani=datetime.now().isoformat(),
        ogrenci_no=veri.kullanici_adi,  # öğrenci numarası profile kendiliğinden yazılır
    )
    db.add(kullanici_db)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu öğrenci numarası zaten kayıtlı",
        ) from None
    db.refresh(kullanici_db)
    return Kullanici.model_validate(kullanici_db, from_attributes=True)


@router.post("/token", response_model=Token)
def auth_token(
    form_verisi: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> Token:
    """Giriş: form-encoded `username`/`password` alır, doğruysa JWT döner.

    `username` öğrencide öğrenci numarası, personelde e-posta adresidir.
    Kullanıcı adı da şifre de yanlış olsa AYNI 401 mesajı döner; böylece
    hangi kullanıcı adlarının kayıtlı olduğu dışarıdan anlaşılamaz.
    """
    kimlik_dogrulama_hatasi = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Kullanıcı adı ya da şifre hatalı",
        headers={"WWW-Authenticate": "Bearer"},
    )
    stmt = select(KullaniciDB).where(KullaniciDB.kullanici_adi == form_verisi.username)
    kullanici = db.execute(stmt).scalar_one_or_none()
    if kullanici is None or not sifre_dogrula(form_verisi.password, kullanici.sifre_ozeti):
        raise kimlik_dogrulama_hatasi

    return Token(access_token=token_uret(kullanici))


@router.post("/gecici-sifre", response_model=GeciciSifre)
def auth_gecici_sifre(
    veri: GeciciSifreIstegi,
    response: Response,
    _: KullaniciDB = Depends(get_current_kutuphaneci),
    db: Session = Depends(get_db),
) -> GeciciSifre:
    """Şifresini unutan öğrenciye geçici şifre (yalnız kütüphaneci; üye 403, tokensiz 401).

    Öğrenci kimliğiyle kütüphaneye gelir; kütüphaneci numarasını yazar. Yalnız üye
    hesabı yenilenir: numara yoksa ya da personel hesabıysa 404. Eski şifre hemen
    geçersiz olur. Geçici şifre yalnız bu cevapta döner, hiçbir yere yazılmaz
    (log yok); veritabanında yalnız bcrypt özeti durur.
    """
    stmt = select(KullaniciDB).where(KullaniciDB.kullanici_adi == veri.ogrenci_no)
    uye = db.execute(stmt).scalar_one_or_none()
    if uye is None or uye.rol != "uye":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bu numarayla kayıtlı öğrenci yok",
        )

    gecici_sifre = gecici_sifre_uret()
    uye.sifre_ozeti = sifre_ozetle(gecici_sifre)
    db.commit()
    # Tarayıcı ya da ara sunucu bu cevabı önbelleğe almasın (içinde şifre var).
    response.headers["Cache-Control"] = "no-store"
    return GeciciSifre(ogrenci_no=uye.kullanici_adi, gecici_sifre=gecici_sifre)
