"""Kullanıcı/Kitap/Nüsha/Ödünç/Rezervasyon için Pydantic modelleri.

Tüm modeller KamelModel tabanından türer: Python'da alan adları snake_case
yazılır, JSON'da camelCase kullanılır (ör. `son_iade_tarihi` → `sonIadeTarihi`).
Girdi modelleri `...Olustur`, sunucunun döndürdüğü çıktı modelleri yalın addır.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic.alias_generators import to_camel

from app.akademik import FAKULTELER, SINIFLAR
from app.guvenlik import GECICI_SIFRE_EN_AZ


class KamelModel(BaseModel):
    """snake_case Python alanlarını camelCase JSON'a bağlayan taban sınıf."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


# --- Kullanıcı ---------------------------------------------------------------

Rol = Literal["uye", "kutuphaneci"]


class KullaniciKayit(KamelModel):
    """`POST /auth/kayit` gövdesi. Rol alanı YOK: kayıt olan herkes `uye` olur.

    Öğrenci, öğrenci numarasıyla kaydolur: `kullaniciAdi` tam 6 rakamdır ve 0 ile
    başlamaz. Uymazsa 422. Kütüphaneci hesabı tohumla açılır, bu kurala tabi
    değildir; giriş (`/auth/token`) bu desene bakmaz.
    """

    # /docs'taki örnek gövde geçerli bir numara içersin (oradan denenince 422 olmasın).
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"kullaniciAdi": "260003", "sifre": "gizli-sifre-1"}]}
    )

    # Öğrenci numarası. 0 ile başlamaz: kartta sıfırla doldurulan üye numarasıyla
    # (ör. 000002) karışmasın.
    kullanici_adi: str = Field(pattern=r"^[1-9][0-9]{5}$")
    sifre: str = Field(min_length=1)


class Kullanici(KamelModel):
    """Sunucunun döndürdüğü kullanıcı. Şifre özeti hiçbir cevapta yer almaz."""

    id: int
    kullanici_adi: str
    rol: Rol
    olusturma_zamani: str


class GeciciSifreIstegi(KamelModel):
    """`POST /auth/gecici-sifre` gövdesi (yalnız kütüphaneci): öğrencinin numarası ve ön yüzün
    ürettiği yeni geçici şifre. Sunucu şifreyi geri göndermez (cevap 204), yalnız bcrypt özetini saklar.

    Numarada desen YOK: personel hesabının adı gelirse 422 değil 404 döner (yalnız üye hesabı
    yenilenir). Şifre kayıttaki kurallardan geçer (en çok 72 bayt, rotada) ve en az 12 karakterdir
    (ön yüz her zaman 12 karakter üretir; daha kısası 422).
    """

    ogrenci_no: str = Field(min_length=1)
    yeni_sifre: str = Field(min_length=GECICI_SIFRE_EN_AZ)


class SifreDegistir(KamelModel):
    """`PUT /profil/sifre` gövdesi. Yeni şifrenin kuralı kayıttakiyle aynı (boş değil, en çok 72 bayt).
    "Yeni şifre (tekrar)" yalnız ön yüzde karşılaştırılır, sunucuya gönderilmez."""

    mevcut_sifre: str = Field(min_length=1)
    yeni_sifre: str = Field(min_length=1)


class ProfilGuncelle(KamelModel):
    """`PUT /profil` gövdesi: beş alan yazılır (ad soyad, fakülte, bölüm, sınıf, e-posta),
    her biri boş olabilir.

    `ogrenciNo` gövdede kalabilir ama YOK SAYILIR: öğrenci numarası kayıtta yazılır
    ve değiştirilemez. Yalnız boşluktan oluşan metin de boş sayılır (None).
    Fakülte, bölüm ve sınıf `akademik.py` listesinden olmalı; bölüm seçilen fakülteye
    ait olmalı (fakültesiz bölüm de olmaz). Kısıtlar boşluklar temizlendikten SONRA
    denetlenir; geçersiz değer 422 döner.
    """

    ad_soyad: str | None = Field(default=None, max_length=100)
    ogrenci_no: str | None = None  # yok sayılır (gövde eskisiyle aynı kalsın diye duruyor)
    fakulte: str | None = None
    bolum: str | None = None
    sinif: str | None = None
    # Basit desen (ad@alan.uzanti). EmailStr ek paket (email-validator) istediği için kullanılmadı.
    e_posta: str | None = Field(default=None, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

    @field_validator("ad_soyad", "fakulte", "bolum", "sinif", "e_posta", mode="before")
    @classmethod
    def bosluklari_temizle(cls, deger: object) -> object:
        """Baştaki/sondaki boşlukları siler; geriye bir şey kalmazsa None yapar."""
        if isinstance(deger, str):
            deger = deger.strip()
            return deger or None
        return deger

    @field_validator("sinif")
    @classmethod
    def sinif_listede(cls, deger: str | None) -> str | None:
        if deger is not None and deger not in SINIFLAR:
            raise ValueError("Listede olmayan sınıf")
        return deger

    @model_validator(mode="after")
    def fakulte_ve_bolum_uyumlu(self) -> "ProfilGuncelle":
        """İki alan birlikte denetlenir (bölümün geçerliliği fakülteye bağlı)."""
        if self.fakulte is not None and self.fakulte not in FAKULTELER:
            raise ValueError("Listede olmayan fakülte")
        if self.bolum is not None:
            if self.fakulte is None or self.bolum not in FAKULTELER[self.fakulte]:
                raise ValueError("Bölüm seçilen fakülteye ait değil")
        return self


class Profil(KamelModel):
    """`GET/PUT /profil` cevabı. Yalnız profilin SAHİBİNE döner; başka hiçbir cevapta yok."""

    ad_soyad: str | None = None
    ogrenci_no: str | None = None
    fakulte: str | None = None
    bolum: str | None = None
    sinif: str | None = None
    e_posta: str | None = None
    tamam: bool  # altı alan da dolu mu (öğrenci numarası kayıttan gelir; beşini üye doldurur)
    # Yalnız okunur: geçen ayın ilk 3'ündeyse "Kasım 2026" (öğrenci kartındaki "Ayın Okuru" rozeti).
    ayin_okuru: str | None = None


# --- Okur Ligi -------------------------------------------------------------------


class OkurLigiSatiri(KamelModel):
    """Sıralamada bir satır. Yalnız görünen ad ("Elif K.") ve sayı; öğrenci no, bölüm,
    e-posta ya da kitap adları YOK."""

    sira: int
    ad: str
    kitap_sayisi: int
    benim: bool


class AyinOkurlari(KamelModel):
    """Geçen ayın ilk 3'ü ("Ayın Okuru"), istek anında hesaplanır."""

    ay: str  # "Kasım"
    yil: int
    ilk_uc: list[OkurLigiSatiri]


class OkurLigi(KamelModel):
    """`GET /okur-ligi` cevabı (yalnız üye): bu ayın sıralaması ve geçen ayın ilk 3'ü."""

    ay: str  # "Aralık"
    yil: int
    kalan_gun: int  # ayın son gününe kaç gün var (son gün 0)
    katiliyorum: bool
    gorunen_adim: str | None  # "Elif K." (profil eksikse None)
    siralama: list[OkurLigiSatiri]  # en çok 10 satır
    benim_satirim: OkurLigiSatiri | None  # ilk 10'un dışındaysam
    ilk3_icin_gereken: int | None  # ilk 3'e girmek için kaç kitap daha; ilk 3'teysem ya da katılmıyorsam None
    gecen_ay: AyinOkurlari


class Rozet(KamelModel):
    """Bir rozetin durumu: saklanmaz, ödünçlerden hesaplanır (`app/rozetler.py`)."""

    kod: str  # "ilk_kitap" | "zamaninda" | "tur_gezgini" | "kitap_kurdu" (ekran simge ve metni buna göre)
    ad: str
    kazanildi: bool
    sayi: int  # şu anki sayı (gerekeni geçebilir)
    gereken: int


class OkumaOzeti(KamelModel):
    """`GET /okuma` cevabı (yalnız öğrenci, kendi bilgisi): bu ayın okuma hedefi ve rozetler."""

    ay: str  # "Aralık"
    yil: int
    kalan_gun: int  # ayın son gününe kaç gün var (son gün 0; Okur Ligi'yle aynı)
    aylik_hedef: int | None  # boşsa hedef yok
    bu_ay_okunan: int  # Okur Ligi'nin sayım kuralı (ay_sayimi), lige katılmayanda da
    bu_yil_okunan: int  # aynı kural, bu takvim yılı (`yil`): yılda alınan farklı kitap
    rozetler: list[Rozet]


class AylikHedef(KamelModel):
    """`PUT /okuma/hedef` gövdesi: ayda kaç kitap (1-20), `null` hedefi kaldırır.
    Alan zorunlu (yazılmazsa 422): yanlışlıkla boş gövdeyle hedef silinmesin."""

    aylik_hedef: int | None = Field(ge=1, le=20)


class OkurLigiKatilim(KamelModel):
    """`PUT /okur-ligi/katilim` gövdesi: sıralamaya katıl (true) ya da çık (false)."""

    katiliyor: bool


class Fakulte(KamelModel):
    """Bir fakülte ve bölümleri (`GET /secenekler` içinde)."""

    ad: str
    bolumler: list[str]


class ProfilSecenekleri(KamelModel):
    """`GET /secenekler` cevabı (girişsiz): Profilim'deki seçim kutularının listeleri."""

    fakulteler: list[Fakulte]
    siniflar: list[str]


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
    # Henüz gelmemiş kitabın beklenen geliş günü ("2027-01-05"); doluysa kitap "yakında".
    # Bugünden önce olamaz (değişmediyse düzenlemede kalabilir) ve nüshası olan kitaba
    # verilemez: bu iki kural Depo'da (eski değer ve nüshalar orada bilinir).
    beklenen_tarih: date | None = None


class Kitap(KitapOlustur):
    """Sunucunun döndürdüğü, kimliği atanmış kitap (katalog listesi)."""

    id: int


def barkod_temizle(deger: object) -> object:
    """Barkodun baştaki/sondaki boşluğu silinir, küçük harf büyüğe çevrilir ("b006-1 " → "B006-1").
    Nüsha ekleme, barkod düzeltme ve barkodla arama aynı kuralı kullanır; okuyucunun ya da elle
    yazmanın farkı aynı nüshayı iki ayrı barkodla kaydettirmesin."""
    return deger.strip().upper() if isinstance(deger, str) else deger


class NushaOlustur(KamelModel):
    """`POST /kitaplar/{kitap_id}/nushalar` gövdesi. Kitap kimliği yoldan gelir.
    Barkod `barkod_temizle`'den geçer; boş kalırsa 422."""

    barkod: str = Field(min_length=1)

    @field_validator("barkod", mode="before")
    @classmethod
    def barkod_duzenle(cls, deger: object) -> object:
        return barkod_temizle(deger)


class Nusha(NushaOlustur):
    """Sunucunun döndürdüğü nüsha."""

    id: int
    kitap_id: int
    durum: NushaDurumu = "rafta"
    # Rafta ama sıradaki bir öğrenciye ayrıldı (hazır rezervasyon): başkasına verilemez.
    # Kime ayrıldığı bu herkese açık cevapta YOK (yalnız kütüphanecinin işlem cevaplarında).
    ayrildi: bool = False


class NushaIslemSonucu(Nusha):
    """Kütüphanecinin nüsha ekleme / güncelleme cevabı: bir nüsha sıradaki birine ayrıldıysa
    o öğrencinin numarası ve ayrılan nüshanın barkodu ("Rafa koyma, 260002 için ayır").
    Kayıpta ayrılan nüsha kaybolan değil, kitabın başka bir boş nüshasıdır."""

    ayrilan_ogrenci_no: str | None = None
    ayrilan_barkod: str | None = None


class NushaGuncelle(KamelModel):
    """`PATCH /nushalar/{nusha_id}` gövdesi: barkod düzeltme ve/veya durum, en az biri.
    `oduncte` burada YOK: bir nüsha ödünçe yalnız ödünç verme işlemiyle geçer.
    Barkod `barkod_temizle`'den geçer (boşluk silinir, büyük harf); boş kalırsa 422."""

    durum: Literal["rafta", "kayip"] | None = None
    barkod: str | None = Field(default=None, min_length=1)

    @field_validator("barkod", mode="before")
    @classmethod
    def barkod_duzenle(cls, deger: object) -> object:
        return barkod_temizle(deger)

    @model_validator(mode="after")
    def en_az_bir_alan(self) -> "NushaGuncelle":
        if self.durum is None and self.barkod is None:
            raise ValueError("Durum ya da barkod gönderilmeli")
        return self


class KitapListeOgesi(Kitap):
    """`GET /kitaplar` listesindeki kitap: yalnız okunur nüsha sayıları eklenir
    (kütüphaneci panelindeki kitap satırı "Rafta 2 / 3" göstersin diye; kayıp nüshalar
    toplamda sayılır, rafta değildir)."""

    nusha_sayisi: int
    rafta_sayisi: int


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


class IadeSonucu(Odunc):
    """`POST /oduncler/{id}/iade` cevabı: geri gelen nüsha sıradaki birine ayrıldıysa
    o öğrencinin numarası (kütüphaneci nüshayı rafa koymaz, ayırır). Bekleyen yoksa null."""

    ayrilan_ogrenci_no: str | None = None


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
    kullanici_adi: str  # öğrenci numarası (kütüphaneci panelindeki "Takip" sekmesi)
    barkod: str | None = None  # `hazir` ise ayrılan nüshanın barkodu (Hesabım, Takip)
