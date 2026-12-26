"""Giriş uç noktası için sabit pencere (fixed window) hız sınırlayıcı (ek puan E3).

Ders kalıbı (hafta12 `hiz_siniri.py`): hazır paket (`slowapi`) değil, kendi `Depends`
fonksiyonumuz; middleware değil, yalnız `POST /auth/token` rotasına bağlanır (kaba kuvvete
açık olan o).

Ders kodundan tek fark ANAHTAR: yalnız IP değil, IP + kullanıcı adı (kullanıcının seçimi).
Kampüste öğrenciler aynı ağdan (aynı IP) gelir; yalnız IP sayılsaydı biri 5 kez yanlış
girince herkes bir dakika giriş yapamazdı. Böylece bir hesaba aynı yerden yapılan tahmin
yine sınırlı, ama aynı ağdaki başka öğrenciler kilitlenmez.

Bilinen eksikler (raporda): sayaç tek süreçte, bellekte tutulur (sunucu yeniden başlayınca
sıfırlanır; birden çok süreçte her birinin kendi sayacı olur); çok farklı IP'den yapılan
dağıtık deneme bu yöntemle durmaz.
"""

import time

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm

from app.ayarlar import get_ayarlar

# anahtar: "IP|kullanıcı adı"; değer: (penceredeki deneme sayısı, pencerenin başladığı an [time.time()])
hiz_siniri_deposu: dict[str, tuple[int, float]] = {}


def hiz_sinirlayici(
    request: Request,
    form_verisi: OAuth2PasswordRequestForm = Depends(),
) -> None:
    """`/auth/token` rotasına `Depends(hiz_sinirlayici)` ile bağlanır.

    Formu rota da `Depends()` ile aldığı için FastAPI onu bir kez okur, ikisine aynısını verir.
    Pencere dolmuşsa sayaç sıfırlanır; sınır aşılırsa `429` + `Retry-After` (saniye).
    Doğru şifreli deneme de sayılır (ders kodu gibi): sınır her denemeye uygulanır.
    """
    ayarlar = get_ayarlar()
    ip = request.client.host if request.client else "bilinmeyen"
    # Büyük/küçük harf ve boşlukla aynı hesaba ayrı sayaç açılmasın
    anahtar = f"{ip}|{form_verisi.username.strip().lower()}"
    simdi = time.time()

    sayac, pencere_baslangici = hiz_siniri_deposu.get(anahtar, (0, simdi))
    if simdi - pencere_baslangici >= ayarlar.hiz_siniri_pencere_saniye:
        sayac, pencere_baslangici = 0, simdi

    sayac += 1
    hiz_siniri_deposu[anahtar] = (sayac, pencere_baslangici)

    if sayac > ayarlar.hiz_siniri_max_deneme:
        kalan_saniye = ayarlar.hiz_siniri_pencere_saniye - (simdi - pencere_baslangici)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Çok fazla deneme yaptın, biraz sonra tekrar dene",
            headers={"Retry-After": str(max(int(kalan_saniye), 1))},
        )
