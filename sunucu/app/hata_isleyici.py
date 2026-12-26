"""Doğrulama (422) hatası işleyicisi: gönderilen değeri cevaba geri yazmaz.

FastAPI'nin varsayılan 422 cevabı her hatanın yanına gönderilen değeri
(`input`) ve kuralın ayrıntısını (`ctx`) ekler. Şifre alanı kısa ya da boş
olduğunda bu, şifrenin kendisinin cevapta geri dönmesi demektir. Bu işleyici
yalnız `loc` (hangi alan), `msg` (ne yanlış) ve `type`'ı bırakır.

`app/main.py`'ye `app.add_exception_handler(RequestValidationError, ...)` ile
bağlanır (ders hafta11 `hata_isleyici.py` kalıbı). Cevabın biçimi aynı kalır:
`{"detail": [...]}`; ön yüz listeyi zaten sabit Türkçe metne çeviriyor.
"""

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


async def dogrulama_hatasi_isleyici(request: Request, exc: RequestValidationError) -> JSONResponse:
    """422 cevabında yalnız alanın yeri, mesaj ve hata türü döner; gönderilen değer dönmez."""
    hatalar = [
        {"loc": hata["loc"], "msg": hata["msg"], "type": hata["type"]}
        for hata in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": hatalar})
