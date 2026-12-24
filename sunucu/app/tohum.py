"""Örnek veri yükleyen tohumlama betiği (ödev §7 O9).

Çalıştırma: `python -m app.tohum` (sunucu/ klasöründen, .venv etkinken).

Veritabanında herhangi bir kullanıcı ya da kitap varsa HİÇBİR ŞEY yapmaz:
var olan veriyi silmez, ikinci çalıştırmada hata vermez. Baştan yüklemek için
sunucuyu durdurup kutuphane.db dosyasını elle silin.
"""

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.guvenlik import sifre_ozetle
from app.orm_modeller import KitapDB, KullaniciDB, NushaDB, OduncDB, RezervasyonDB
from app.veritabani import Base, SessionLocal, engine

# (başlık, yazar, yayın yılı, kategori). 28 kitap: boyut=20 ile katalog 2 sayfa olur.
# "Bilgisayar & Yazılım": ödev §1.7 Adım 4'teki & tuzağını ön yüzde görünür kılar.
KITAPLAR = [
    ("Tutunamayanlar", "Oğuz Atay", 1972, "Roman"),
    ("Kürk Mantolu Madonna", "Sabahattin Ali", 1943, "Roman"),
    ("İnce Memed", "Yaşar Kemal", 1955, "Roman"),
    ("Saatleri Ayarlama Enstitüsü", "Ahmet Hamdi Tanpınar", 1961, "Roman"),
    ("Huzur", "Ahmet Hamdi Tanpınar", 1949, "Roman"),
    ("Aylak Adam", "Yusuf Atılgan", 1959, "Roman"),
    ("Çalıkuşu", "Reşat Nuri Güntekin", 1922, "Roman"),
    ("Suç ve Ceza", "Fyodor Dostoyevski", 1866, "Roman"),
    ("Sefiller", "Victor Hugo", 1862, "Roman"),
    ("Zamanın Kısa Tarihi", "Stephen Hawking", 1988, "Bilim"),
    ("Kozmos", "Carl Sagan", 1980, "Bilim"),
    ("Gen Bencildir", "Richard Dawkins", 1976, "Bilim"),
    ("Türlerin Kökeni", "Charles Darwin", 1859, "Bilim"),
    ("Evrenin Zarafeti", "Brian Greene", 1999, "Bilim"),
    ("Nutuk", "Mustafa Kemal Atatürk", 1927, "Tarih"),
    ("Osmanlı İmparatorluğu Klasik Çağ", "Halil İnalcık", 1973, "Tarih"),
    ("Tüfek, Mikrop ve Çelik", "Jared Diamond", 1997, "Tarih"),
    ("Sapiens", "Yuval Noah Harari", 2011, "Tarih"),
    ("Bizans Devleti Tarihi", "Georg Ostrogorsky", 1940, "Tarih"),
    ("Temiz Kod", "Robert C. Martin", 2008, "Bilgisayar & Yazılım"),
    ("Pragmatik Programcı", "Andrew Hunt, David Thomas", 1999, "Bilgisayar & Yazılım"),
    ("Algoritmalara Giriş", "Thomas H. Cormen vd.", 1990, "Bilgisayar & Yazılım"),
    ("Bilgisayar Ağları", "Andrew S. Tanenbaum", 1981, "Bilgisayar & Yazılım"),
    ("Tasarım Kalıpları", "Erich Gamma vd.", 1994, "Bilgisayar & Yazılım"),
    ("Memleketimden İnsan Manzaraları", "Nazım Hikmet", 1966, "Şiir"),
    ("Otuz Beş Yaş", "Cahit Sıtkı Tarancı", 1946, "Şiir"),
    ("Garip", "Orhan Veli Kanık", 1941, "Şiir"),
    ("Kendi Gök Kubbemiz", "Yahya Kemal Beyatlı", 1961, "Şiir"),
]

# Bazı kitapların nüsha sayısı bilerek sabit; diğerleri 1-3 arası.
# Tutunamayanlar ve Sapiens tek nüshalı: nüsha ödünçte olunca rafta nüsha kalmaz.
NUSHA_SAYISI = {"Tutunamayanlar": 1, "Sapiens": 1, "Huzur": 2}


def tohum_verisi_ekle(db: Session) -> None:
    """Veritabanı BOŞSA hesapları, kitapları, nüshaları, ödünçleri ve bir
    rezervasyonu ekler; doluysa hiçbir şey yapmaz (hiçbir şey silinmez)."""
    dolu = (
        db.execute(select(KullaniciDB)).scalars().first() is not None
        or db.execute(select(KitapDB)).scalars().first() is not None
    )
    if dolu:
        print("Veritabanında zaten veri var, tohumlama ATLANDI (hiçbir şey silinmedi).")
        print("Baştan yüklemek için sunucuyu durdurup kutuphane.db dosyasını silin.")
        return

    simdi = datetime.now()

    # --- Hesaplar: her rolden (deneme hesapları README'de) ---
    kutuphaneci = KullaniciDB(kullanici_adi="kutuphaneci", sifre_ozeti=sifre_ozetle("kutuphaneci123"),
                              rol="kutuphaneci", olusturma_zamani=simdi.isoformat())
    uye1 = KullaniciDB(kullanici_adi="uye1", sifre_ozeti=sifre_ozetle("uye123"),
                       rol="uye", olusturma_zamani=simdi.isoformat())
    uye2 = KullaniciDB(kullanici_adi="uye2", sifre_ozeti=sifre_ozetle("uye123"),
                       rol="uye", olusturma_zamani=simdi.isoformat())
    db.add_all([kutuphaneci, uye1, uye2])

    # --- Kitaplar ve nüshalar (ISBN'ler örnektir, gerçek değildir) ---
    nushalar: dict[str, list[NushaDB]] = {}
    for sira, (baslik, yazar, yil, kategori) in enumerate(KITAPLAR, start=1):
        adet = NUSHA_SAYISI.get(baslik, sira % 3 + 1)
        kitap = KitapDB(baslik=baslik, yazar=yazar, isbn=f"978-000-000-{sira:03d}",
                        yayin_yili=yil, kategori=kategori)
        kitap.nushalar = [NushaDB(barkod=f"B{sira:03d}-{no}", durum="rafta")
                          for no in range(1, adet + 1)]
        db.add(kitap)
        nushalar[baslik] = kitap.nushalar

    # --- Farklı durumda nüshalar: bir kayıp (kitabın diğer nüshası rafta kalır) ---
    nushalar["Huzur"][0].durum = "kayip"

    # --- Ödünçler (her üyede en çok 2 aktif: limit 3'ün altında) ---
    def odunc_ekle(nusha: NushaDB, uye: KullaniciDB, kac_gun_once: int,
                   iade_kac_gun_once: int | None = None) -> None:
        alis = simdi - timedelta(days=kac_gun_once)
        iade_edildi = iade_kac_gun_once is not None
        db.add(OduncDB(
            nusha=nusha,
            kullanici=uye,
            alis_tarihi=alis.isoformat(),
            son_iade_tarihi=(alis + timedelta(days=14)).isoformat(),
            iade_tarihi=(simdi - timedelta(days=iade_kac_gun_once)).isoformat() if iade_edildi else None,
            durum="iade_edildi" if iade_edildi else "aktif",
        ))
        if not iade_edildi:
            nusha.durum = "oduncte"

    odunc_ekle(nushalar["Kürk Mantolu Madonna"][0], uye1, kac_gun_once=3)       # aktif
    odunc_ekle(nushalar["Zamanın Kısa Tarihi"][0], uye1, kac_gun_once=20)       # gecikmiş (6 gün)
    odunc_ekle(nushalar["İnce Memed"][0], uye1, kac_gun_once=40, iade_kac_gun_once=30)  # iade edildi
    odunc_ekle(nushalar["Tutunamayanlar"][0], uye2, kac_gun_once=5)             # aktif, rafta nüsha kalmadı
    odunc_ekle(nushalar["Sapiens"][0], uye2, kac_gun_once=16)                   # gecikmiş (2 gün), rafta kalmadı
    odunc_ekle(nushalar["Temiz Kod"][0], uye2, kac_gun_once=25, iade_kac_gun_once=12)   # iade edildi

    # --- Bekleyen rezervasyon: uye1, rafta nüshası olmayan Tutunamayanlar'ı bekliyor.
    # Sapiens bilerek rezervasyonsuz: ödevin kontrol noktasında üye onu rezerve eder.
    tutunamayanlar = nushalar["Tutunamayanlar"][0].kitap
    db.add(RezervasyonDB(kitap=tutunamayanlar, kullanici=uye1,
                         olusturma_zamani=(simdi - timedelta(days=2)).isoformat(), durum="bekliyor"))

    db.commit()

    print(f"{len(db.execute(select(KullaniciDB)).scalars().all())} kullanıcı, "
          f"{len(db.execute(select(KitapDB)).scalars().all())} kitap, "
          f"{len(db.execute(select(NushaDB)).scalars().all())} nüsha, "
          f"{len(db.execute(select(OduncDB)).scalars().all())} ödünç, "
          f"{len(db.execute(select(RezervasyonDB)).scalars().all())} rezervasyon eklendi.")


if __name__ == "__main__":
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        tohum_verisi_ekle(db)
