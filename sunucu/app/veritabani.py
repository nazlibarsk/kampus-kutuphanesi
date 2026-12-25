"""Veritabanı bağlantısı: engine, oturum fabrikası, ORM taban sınıfı.

Uygulamada tek bir `engine` vardır; `kutuphane.db` SQLite dosyasına bağlanır.
Her istek için ayrı bir `Session` açılır ve istek bitince kapatılır (`get_db`).
"""

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.arama import sade_metin
from app.ayarlar import get_ayarlar


def sqlite_yazma_kilidi_uygula(engine_nesnesi: Engine) -> None:
    """SQLite'ın her transaction'ı BEGIN IMMEDIATE ile başlatmasını sağlar.

    Varsayılan BEGIN DEFERRED, ilk yazmaya kadar kilit almaz. BEGIN IMMEDIATE
    transaction başlar başlamaz yazma kilidi alır; böylece iki istek aynı anda
    aynı nüshayı ödünç vermeye çalışamaz. pysqlite'ın kendi otomatik BEGIN'i
    önce kapatılır, yoksa bizim gönderdiğimiz BEGIN IMMEDIATE ile çakışır.
    """

    @event.listens_for(engine_nesnesi, "connect")
    def _pysqlite_otomatik_baslatmayi_kapat(dbapi_baglanti, _kayit):
        dbapi_baglanti.isolation_level = None

    @event.listens_for(engine_nesnesi, "begin")
    def _begin_immediate_gonder(baglanti):
        baglanti.exec_driver_sql("BEGIN IMMEDIATE")


def sqlite_yabanci_anahtar_ac(engine_nesnesi: Engine) -> None:
    """SQLite yabancı anahtar (FOREIGN KEY) kısıtını varsayılan olarak denetlemez;
    her yeni bağlantıda `PRAGMA foreign_keys = ON` ile açar. Böylece var olmayan
    bir kitaba nüsha ya da var olmayan bir nüshaya ödünç eklenemez.

    Ders kodunda yoktur (bilinçli ek): `ForeignKey` yalnız kâğıt üstünde kalmasın,
    veritabanı da ilişkiyi korusun. Gerçek ve test engine'i bu fonksiyonu
    birlikte çağırır, ikisi aynı davranır.
    """

    @event.listens_for(engine_nesnesi, "connect")
    def _yabanci_anahtari_ac(dbapi_baglanti, _kayit):
        dbapi_baglanti.execute("PRAGMA foreign_keys = ON")


def sqlite_arama_fonksiyonu_ekle(engine_nesnesi: Engine) -> None:
    """Her yeni bağlantıda SQLite'a `sade(metin)` fonksiyonunu tanıtır (Python'daki
    `sade_metin`). Katalog araması (E4) sorguda `func.sade(baslik + ' ' + yazar)`
    kullanır: Türkçe harfler ve büyük/küçük harf fark etmez ("kurk" → "Kürk").

    Ders kodunda yoktur (bilinçli ek): SQLite'ın LIKE'ı büyük/küçük harfi yalnız İngilizce
    harflerde eşit sayar. Sade metin saklanmaz, her aramada o anki başlık ve yazardan
    hesaplanır; böylece eşitlenecek bir kopya yoktur. Gerçek ve test engine'i bu
    fonksiyonu birlikte çağırır. `deterministic=True`: aynı girdiye hep aynı sonuç.
    """

    @event.listens_for(engine_nesnesi, "connect")
    def _sade_fonksiyonunu_tanit(dbapi_baglanti, _kayit):
        dbapi_baglanti.create_function("sade", 1, sade_metin, deterministic=True)


# Dosya yolu ayarlardan okunur (varsayılan kutuphane.db; testlerde ":memory:").
# echo=True yapılırsa çalışan her SQL cümlesi konsola yazılır.
engine = create_engine(f"sqlite:///{get_ayarlar().veritabani_yolu}", echo=False)
sqlite_yazma_kilidi_uygula(engine)
sqlite_yabanci_anahtar_ac(engine)
sqlite_arama_fonksiyonu_ekle(engine)


class Base(DeclarativeBase):
    """Tüm ORM modellerinin (KullaniciDB, KitapDB, ...) miras aldığı taban sınıf."""


SessionLocal = sessionmaker(bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Her istek için yeni bir Session açar, istek bitince (hata olsa bile) kapatır."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
