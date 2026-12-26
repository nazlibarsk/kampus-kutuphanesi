"""SQLAlchemy ORM modelleri: bir veritabanı satırının Python temsili.

Bu sınıflar `app/modeller.py`'deki Pydantic modellerinden ayrıdır. Rotalar
bunları `model_validate(from_attributes=True)` ile Pydantic nesnelerine çevirir.
Tarihler ISO metin olarak saklanır (`datetime.now().isoformat()`).
"""

from sqlalchemy import ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.veritabani import Base


class KullaniciDB(Base):
    """Bir `kullanicilar` satırı.

    `sifre_ozeti` bcrypt çıktısıdır; düz metin şifre asla saklanmaz.
    `rol` `'uye'` ya da `'kutuphaneci'` olur.
    """

    __tablename__ = "kullanicilar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_adi: Mapped[str] = mapped_column(unique=True)
    sifre_ozeti: Mapped[str]
    rol: Mapped[str] = mapped_column(default="uye")
    olusturma_zamani: Mapped[str]

    # Profil (yalnız üye doldurur; öğrenci no kayıtta yazılır, gerisi boş). Hepsi doluysa
    # üye ödünç alabilir. Fakülte/bölüm/sınıf `akademik.py` listesinden (doğrulama Pydantic'te).
    # Öğrenci numarası benzersiz: SQLite birden çok NULL'a izin verir, boş profiller çakışmaz.
    ad_soyad: Mapped[str | None]
    ogrenci_no: Mapped[str | None] = mapped_column(unique=True)
    fakulte: Mapped[str | None]
    bolum: Mapped[str | None]
    sinif: Mapped[str | None]
    e_posta: Mapped[str | None]
    # Okur Ligi: öğrenci kendisi katılırsa True; katılmayan sıralamada hiç görünmez.
    siralamada: Mapped[bool] = mapped_column(default=False)
    # Okuma hedefi: her ay geçerli, ayda kaç kitap (1-20, doğrulama Pydantic'te); boşsa hedef yok.
    aylik_hedef: Mapped[int | None] = mapped_column(default=None)

    # cascade YOK: kullanıcı silme rotası yoktur; geçmiş kayıtlar korunur.
    oduncler: Mapped[list["OduncDB"]] = relationship(back_populates="kullanici")
    rezervasyonlar: Mapped[list["RezervasyonDB"]] = relationship(
        back_populates="kullanici"
    )


class KitapDB(Base):
    """Bir `kitaplar` satırı. Bir kitabın birden çok nüshası olur (1–N)."""

    __tablename__ = "kitaplar"

    id: Mapped[int] = mapped_column(primary_key=True)
    baslik: Mapped[str]
    yazar: Mapped[str]
    isbn: Mapped[str] = mapped_column(unique=True)
    yayin_yili: Mapped[int]
    kategori: Mapped[str]
    ozet: Mapped[str | None]  # isteğe bağlı tanıtım metni; boş olabilir (NULL)
    # Henüz gelmemiş kitabın beklenen geliş günü (ISO "2027-01-05"). Dolu ve hiç nüshası
    # yoksa kitap "yakında" sayılır; ilk nüsha eklenince aynı işlemde boşalır.
    beklenen_tarih: Mapped[str | None]

    # Kitap silinince nüshaları da silinir. Ödünç ya da rezervasyon kaydı olan kitabın
    # silinmesini Depo 409 ile engeller (kayıt silinmez, Z4); cascade yalnız geçmişsiz
    # nüshalara uğrar.
    nushalar: Mapped[list["NushaDB"]] = relationship(
        back_populates="kitap", cascade="all, delete-orphan"
    )
    rezervasyonlar: Mapped[list["RezervasyonDB"]] = relationship(
        back_populates="kitap", cascade="all, delete-orphan"
    )


class NushaDB(Base):
    """Bir `nushalar` satırı: rafta duran tek bir fiziksel kitap.

    `durum`: `'rafta'`, `'oduncte'` ya da `'kayip'`.
    """

    __tablename__ = "nushalar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kitap_id: Mapped[int] = mapped_column(ForeignKey("kitaplar.id"))
    barkod: Mapped[str] = mapped_column(unique=True)
    durum: Mapped[str] = mapped_column(default="rafta")

    kitap: Mapped["KitapDB"] = relationship(back_populates="nushalar")
    # Ödünç kaydı olan nüsha silinemez (Depo 409); cascade burada fiilen bir şey silmez.
    oduncler: Mapped[list["OduncDB"]] = relationship(
        back_populates="nusha", cascade="all, delete-orphan"
    )


class OduncDB(Base):
    """Bir `oduncler` satırı.

    İade edilen ödünç silinmez, `durum='iade_edildi'` olur. Bu yüzden bir
    nüshanın zamanla birden çok ödünç kaydı olabilir (en çok biri aktif).
    """

    __tablename__ = "oduncler"

    id: Mapped[int] = mapped_column(primary_key=True)
    nusha_id: Mapped[int] = mapped_column(ForeignKey("nushalar.id"))
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"))
    alis_tarihi: Mapped[str]
    son_iade_tarihi: Mapped[str]
    iade_tarihi: Mapped[str | None]
    durum: Mapped[str] = mapped_column(default="aktif")
    # E5: süre yalnız bir kez uzatılabilir; uzatılınca True olur.
    uzatildi: Mapped[bool] = mapped_column(default=False)

    nusha: Mapped["NushaDB"] = relationship(back_populates="oduncler")
    kullanici: Mapped["KullaniciDB"] = relationship(back_populates="oduncler")


class RezervasyonDB(Base):
    """Bir `rezervasyonlar` satırı.

    `durum`: `'bekliyor'`, `'hazir'`, `'iptal'` ya da `'tamamlandi'`.
    İptal edilen rezervasyon silinmez, durumu `'iptal'` olur.
    """

    __tablename__ = "rezervasyonlar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kitap_id: Mapped[int] = mapped_column(ForeignKey("kitaplar.id"))
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"))
    olusturma_zamani: Mapped[str]
    durum: Mapped[str] = mapped_column(default="bekliyor")
    # Rezervasyon `hazir` olunca bu kişiye ayrılan nüsha (iade, yeni nüsha ya da rafa dönen nüsha
    # sıradaki ilk kişiye ayrılır). `bekliyor`'da boş; `tamamlandi`/`iptal`'de geçmiş olarak kalır.
    nusha_id: Mapped[int | None] = mapped_column(ForeignKey("nushalar.id"))

    kitap: Mapped["KitapDB"] = relationship(back_populates="rezervasyonlar")
    kullanici: Mapped["KullaniciDB"] = relationship(back_populates="rezervasyonlar")
    nusha: Mapped["NushaDB | None"] = relationship()


# Bir nüsha için en çok bir AKTİF ödünç kaydı olabilir (kısmi UNIQUE indeks).
# Düz UNIQUE(nusha_id) olmaz, çünkü iade edilen eski kayıtlar silinmiyor.
# Depo'daki kontrol bir şekilde atlanırsa bu indeks IntegrityError fırlatır
# ve son güvence olur.
Index(
    "ux_oduncler_aktif_nusha",
    OduncDB.nusha_id,
    unique=True,
    sqlite_where=(OduncDB.durum == "aktif"),
)

# Bir nüsha aynı anda en çok BİR kişiye ayrılabilir (en çok bir `hazir` rezervasyon).
# Aynı kalıp: Depo'daki kontrol atlanırsa bu indeks IntegrityError fırlatır.
Index(
    "ux_rezervasyonlar_hazir_nusha",
    RezervasyonDB.nusha_id,
    unique=True,
    sqlite_where=(RezervasyonDB.durum == "hazir"),
)
