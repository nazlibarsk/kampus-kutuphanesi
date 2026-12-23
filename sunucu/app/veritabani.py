"""Veritabanı bağlantısı: engine, oturum fabrikası, ORM taban sınıfı.

Uygulamada tek bir `engine` vardır; `kutuphane.db` SQLite dosyasına bağlanır.
Her istek için ayrı bir `Session` açılır ve istek bitince kapatılır (`get_db`).
"""

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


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


# echo=True yapılırsa çalışan her SQL cümlesi konsola yazılır.
engine = create_engine("sqlite:///kutuphane.db", echo=False)
sqlite_yazma_kilidi_uygula(engine)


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
