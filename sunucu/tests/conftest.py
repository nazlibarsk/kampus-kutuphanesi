"""Ortak pytest fixture'ları: her test BOŞ, bellekte kurulan ayrı bir veritabanıyla başlar."""

import os

# app'ten HERHANGİ bir şey import edilmeden ÖNCE çalışmalı:
# - Gerçek engine de belleğe kurulur; main.py'deki create_all kutuphane.db'ye dokunmaz.
# - Testler .env dosyasına bağlı kalmaz (temiz klonda da çalışır). Bu anahtar
#   yalnız testler içindir, gerçek SECRET_KEY değildir (HS256 için en az 32 bayt).
os.environ["VERITABANI_YOLU"] = ":memory:"
os.environ["SECRET_KEY"] = "yalnizca-testler-icin-kullanilan-gizli-anahtar"

from datetime import datetime  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.guvenlik import sifre_ozetle, token_uret  # noqa: E402
from app.hiz_siniri import hiz_siniri_deposu  # noqa: E402
from app.main import app  # noqa: E402
from app.orm_modeller import KullaniciDB  # noqa: E402
from app.veritabani import (  # noqa: E402
    Base,
    get_db,
    sqlite_arama_fonksiyonu_ekle,
    sqlite_yabanci_anahtar_ac,
    sqlite_yazma_kilidi_uygula,
)


@pytest.fixture(autouse=True)
def _hiz_siniri_sifirla():
    """Giriş hız sınırı sayacı bellekte, modül düzeyinde tutulur (E3): bir testin denemeleri
    ötekine taşınmasın diye her test boş sayaçla başlar (ders hafta12 testleri de temizler)."""
    hiz_siniri_deposu.clear()
    yield
    hiz_siniri_deposu.clear()


@pytest.fixture
def test_db_session_fabrikasi():
    """Her test için YENİ ve BOŞ bir `:memory:` SQLite veritabanı kurar.

    `StaticPool` + `check_same_thread=False`: test içindeki tüm Session'lar aynı
    bağlantıyı paylaşır (yoksa her bağlantı kendi boş veritabanını görürdü).
    Yazma kilidi, yabancı anahtar ve arama fonksiyonu gerçek engine'dekiyle AYNI fonksiyonlarla uygulanır.
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    sqlite_yazma_kilidi_uygula(engine)
    sqlite_yabanci_anahtar_ac(engine)
    sqlite_arama_fonksiyonu_ekle(engine)
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine)
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def client(test_db_session_fabrikasi):
    """Rotaların `get_db` bağımlılığını test veritabanına yönlendiren TestClient."""

    def get_db_test():
        db = test_db_session_fabrikasi()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = get_db_test
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def _tohum_kullanicilar(test_db_session_fabrikasi):
    """Test veritabanına bir kütüphaneci ve profili dolu iki üye ekler (id'leri atanmış döner).

    Kütüphaneci kayıt rotasıyla oluşturulamaz; tohum betiği gibi doğrudan eklenir.
    """
    db = test_db_session_fabrikasi()
    try:
        simdi = datetime.now().isoformat()
        kutuphaneci = KullaniciDB(
            kullanici_adi="kutuphaneci@example.com",  # personel e-postayla giriş yapar (tohumla aynı)
            sifre_ozeti=sifre_ozetle("kutuphaneci123"),
            rol="kutuphaneci",
            olusturma_zamani=simdi,
            ad_soyad="Ayşe Demir",  # tohumla aynı; öğrenci alanları boş
        )
        # Üyelerin profili dolu: ödünç testleri profil kuralına takılmasın
        # (profilsiz üye test_profil.py'de kayıt uç noktasıyla açılır).
        # Öğrencinin kullanıcı adı öğrenci numarasıdır (tohumla aynı); ogrenci_no da odur.
        uye1 = KullaniciDB(
            kullanici_adi="260001",
            sifre_ozeti=sifre_ozetle("uye123"),
            rol="uye",
            olusturma_zamani=simdi,
            ad_soyad="Elif Kaya",
            ogrenci_no="260001",
            fakulte="Mühendislik Fakültesi",
            bolum="Bilgisayar Mühendisliği",
            sinif="3. sınıf",
            e_posta="elif.kaya@example.com",
        )
        uye2 = KullaniciDB(
            kullanici_adi="260002",
            sifre_ozeti=sifre_ozetle("uye123"),
            rol="uye",
            olusturma_zamani=simdi,
            ad_soyad="Mert Aydın",
            ogrenci_no="260002",
            fakulte="İktisadi ve İdari Bilimler Fakültesi",
            bolum="İşletme",
            sinif="2. sınıf",
            e_posta="mert.aydin@example.com",
        )
        db.add_all([kutuphaneci, uye1, uye2])
        db.commit()
        for kullanici in (kutuphaneci, uye1, uye2):
            db.refresh(kullanici)
        return kutuphaneci, uye1, uye2
    finally:
        db.close()


@pytest.fixture
def kutuphaneci_token(_tohum_kullanicilar):
    """Giriş isteği atmadan, `token_uret` ile doğrudan geçerli kütüphaneci JWT'si."""
    kutuphaneci, _, _ = _tohum_kullanicilar
    return token_uret(kutuphaneci)


@pytest.fixture
def uye_token(_tohum_kullanicilar):
    """uye1 için JWT."""
    _, uye1, _ = _tohum_kullanicilar
    return token_uret(uye1)


@pytest.fixture
def uye2_token(_tohum_kullanicilar):
    """uye2 için JWT (sahiplik testleri: başkasının kaydına erişim 403)."""
    _, _, uye2 = _tohum_kullanicilar
    return token_uret(uye2)
