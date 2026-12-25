"""Kullanıcı/Kitap/Nüsha/Ödünç/Rezervasyon için Pydantic modelleri.

Tüm modeller KamelModel tabanından türer: Python'da alan adları snake_case
yazılır, JSON'da camelCase kullanılır (ör. `son_iade_tarihi` → `sonIadeTarihi`).
Girdi modelleri `...Olustur`, sunucunun döndürdüğü çıktı modelleri yalın addır.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class KamelModel(BaseModel):
    """snake_case Python alanlarını camelCase JSON'a bağlayan taban sınıf."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


# --- Kullanıcı ---------------------------------------------------------------

Rol = Literal["uye", "kutuphaneci"]


class KullaniciKayit(KamelModel):
    """`POST /auth/kayit` gövdesi. Rol alanı YOK: kayıt olan herkes `uye` olur."""

    kullanici_adi: str = Field(min_length=1)
    sifre: str = Field(min_length=1)


class Kullanici(KamelModel):
    """Sunucunun döndürdüğü kullanıcı. Şifre özeti hiçbir cevapta yer almaz."""

    id: int
    kullanici_adi: str
    rol: Rol
    olusturma_zamani: str


class Token(BaseModel):
    """`POST /auth/token` cevabı. KamelModel'den TÜREMEZ: OAuth2 standardı ve
    `/docs`'taki Authorize düğmesi `access_token` adını aynen bekler."""

    access_token: str
    token_type: str = "bearer"


# --- Kitap ve nüsha ----------------------------------------------------------

NushaDurumu = Literal["rafta", "oduncte", "kayip"]


class KitapOlustur(KamelModel):
    """Kütüphanecinin gönderdiği kitap verisi (POST ve PUT gövdesi)."""

    baslik: str = Field(min_length=1)
    yazar: str = Field(min_length=1)
    isbn: str = Field(min_length=1)
    yayin_yili: int = Field(gt=0)
    kategori: str = Field(min_length=1)
    # İsteğe bağlı kısa tanıtım (ödev §1.4'te "önerilen" alanlara ek). Boş olabilir.
    ozet: str | None = Field(default=None, max_length=2000)


class Kitap(KitapOlustur):
    """Sunucunun döndürdüğü, kimliği atanmış kitap (katalog listesi)."""

    id: int


class NushaOlustur(KamelModel):
    """`POST /kitaplar/{kitap_id}/nushalar` gövdesi. Kitap kimliği yoldan gelir."""

    barkod: str = Field(min_length=1)


class Nusha(NushaOlustur):
    """Sunucunun döndürdüğü nüsha."""

    id: int
    kitap_id: int
    durum: NushaDurumu = "rafta"


class NushaGuncelle(KamelModel):
    """`PATCH /nushalar/{nusha_id}` gövdesi. `oduncte` burada YOK:
    bir nüsha ödünçe yalnız ödünç verme işlemiyle geçer."""

    durum: Literal["rafta", "kayip"]


class KitapDetay(Kitap):
    """`GET /kitaplar/{kitap_id}` cevabı: kitap + nüshaları + rafta sayısı."""

    nushalar: list[Nusha]
    rafta_sayisi: int


# --- Ödünç -------------------------------------------------------------------

OduncDurumu = Literal["aktif", "iade_edildi"]


class OduncOlustur(KamelModel):
    """`POST /oduncler` gövdesi (ödevdeki gibi `nushaId`, `kullaniciId`)."""

    nusha_id: int = Field(gt=0)
    kullanici_id: int = Field(gt=0)


class Odunc(OduncOlustur):
    """Sunucunun döndürdüğü ödünç. Henüz iade edilmediyse `iadeTarihi` null'dır."""

    id: int
    alis_tarihi: str
    son_iade_tarihi: str
    iade_tarihi: str | None = None
    durum: OduncDurumu = "aktif"
    uzatildi: bool = False  # E5: süre bir kez uzatıldıysa True
    # Ekranda göstermek için (ilişkilerden doldurulur; girdi modelinde YOK):
    barkod: str
    kitap_id: int  # Hesabım'da kitap kapağı ve detay bağlantısı için
    kitap_baslik: str
    kullanici_adi: str


# --- Rezervasyon -------------------------------------------------------------

RezervasyonDurumu = Literal["bekliyor", "hazir", "iptal", "tamamlandi"]


class RezervasyonOlustur(KamelModel):
    """`POST /rezervasyonlar` gövdesi. Kullanıcı gövdeden değil token'dan gelir."""

    kitap_id: int = Field(gt=0)


class Rezervasyon(RezervasyonOlustur):
    """Sunucunun döndürdüğü rezervasyon."""

    id: int
    kullanici_id: int
    olusturma_zamani: str
    durum: RezervasyonDurumu = "bekliyor"
    # Ekranda göstermek için (ilişkiden doldurulur; girdi modelinde YOK):
    kitap_baslik: str
