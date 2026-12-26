"""Şifre özetleme ve JWT üretme/doğrulama yardımcıları.

`passlib` yerine `bcrypt`, `python-jose` yerine `PyJWT` doğrudan kullanılır
(ders kodundaki gibi).
"""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.ayarlar import get_ayarlar
from app.orm_modeller import KullaniciDB

# bcrypt en fazla 72 BAYT kabul eder (Türkçe harfler UTF-8'de 2 bayttır).
SIFRE_EN_FAZLA_BAYT = 72

# Geçici şifreyi ön yüz üretir (crypto.getRandomValues, 12 karakter); sunucu yalnız
# bu uzunluktan kısa olmadığını denetler ve bcrypt özetini saklar.
GECICI_SIFRE_EN_AZ = 12


def sifre_cok_uzun_mu(sifre: str) -> bool:
    """Şifre bcrypt'in sınırı olan 72 bayttan uzun mu? (Kayıt ve şifre değiştirme aynı kural.)"""
    return len(sifre.encode("utf-8")) > SIFRE_EN_FAZLA_BAYT


def sifre_ozetle(sifre: str) -> str:
    """Düz metin şifreyi bcrypt ile özetler. Tuz otomatik üretilip özetin içine
    gömülür. (bcrypt en fazla 72 baytlık şifre kabul eder.)"""
    ozet = bcrypt.hashpw(sifre.encode("utf-8"), bcrypt.gensalt())
    return ozet.decode("utf-8")


def sifre_dogrula(sifre: str, ozet: str) -> bool:
    """Girilen şifreyi kayıtlı özetteki tuzla yeniden özetleyip karşılaştırır.
    72 bayttan uzun şifre hiçbir kayıtlı şifreyle eşleşemez: False döner."""
    sifre_bayt = sifre.encode("utf-8")
    if len(sifre_bayt) > SIFRE_EN_FAZLA_BAYT:
        return False
    return bcrypt.checkpw(sifre_bayt, ozet.encode("utf-8"))


def token_uret(kullanici: KullaniciDB) -> str:
    """Kullanıcı kimliğini (`sub`), rolünü ve bitiş zamanını (`exp`) taşıyan JWT üretir."""
    ayarlar = get_ayarlar()
    simdi = datetime.now(timezone.utc)
    payload = {
        "sub": str(kullanici.id),
        "rol": kullanici.rol,
        "exp": simdi + timedelta(minutes=ayarlar.access_token_expire_minutes),
    }
    return jwt.encode(payload, ayarlar.secret_key, algorithm=ayarlar.algorithm)


def token_dogrula(token: str) -> dict:
    """Token'ın imzasını ve süresini doğrular. Geçersizse `jwt.InvalidTokenError`
    fırlatır; `bagimliliklar.py` bunu 401'e çevirir."""
    ayarlar = get_ayarlar()
    return jwt.decode(token, ayarlar.secret_key, algorithms=[ayarlar.algorithm])
