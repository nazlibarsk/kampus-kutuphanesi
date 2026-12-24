"""Rota fonksiyonlarına enjekte edilen bağımlılıklar (Depends)."""

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.depo import Depo
from app.guvenlik import token_dogrula
from app.orm_modeller import KullaniciDB
from app.veritabani import get_db

# /docs'taki Authorize düğmesine token'ın nereden alınacağını söyler.
# Kendisi istek atmaz; token'ı `Authorization: Bearer ...` başlığından okur.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> KullaniciDB:
    """Token'ı doğrular ve o token'ın sahibi olan kullanıcıyı döner.

    Token hiç yoksa `OAuth2PasswordBearer` zaten 401 döner. Token varsa ama
    imzası/süresi geçersizse ya da kullanıcı artık yoksa burada 401 döner:
    "Kim olduğunu kanıtla."
    """
    kimlik_dogrulama_hatasi = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Kimlik doğrulanamadı",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = token_dogrula(token)
        kullanici_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise kimlik_dogrulama_hatasi from None

    kullanici = db.get(KullaniciDB, kullanici_id)
    if kullanici is None:
        raise kimlik_dogrulama_hatasi
    return kullanici


def get_current_kutuphaneci(
    kullanici: KullaniciDB = Depends(get_current_user),
) -> KullaniciDB:
    """`get_current_user`'a zincirlenir. Kullanıcı geçerli ama rolü
    `kutuphaneci` değilse 403 döner: "Seni tanıyorum ama iznin yok."""
    if kullanici.rol != "kutuphaneci":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işlem için kütüphaneci yetkisi gerekir",
        )
    return kullanici


def get_current_uye(
    kullanici: KullaniciDB = Depends(get_current_user),
) -> KullaniciDB:
    """`get_current_user`'a zincirlenir. Rolü `uye` değilse 403 döner
    (rezervasyon yalnız üyeler içindir; ödev §1.5 erişim "Üye")."""
    if kullanici.rol != "uye":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işlem yalnız üyeler içindir",
        )
    return kullanici


def get_depo(db: Session = Depends(get_db)) -> Depo:
    """Rotalara, bu isteğe özel Session ile kurulmuş bir Depo nesnesi verir.
    Zincirleme bağımlılık: get_depo da Depends(get_db) alır."""
    return Depo(db)
