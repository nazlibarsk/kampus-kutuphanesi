"""Okur Ligi'nin veritabanından bağımsız hesapları: ay sınırları, görünen ad, sayım.

Hiçbir şey saklanmaz: sıralama her istekte ödünç kayıtlarından hesaplanır (Depo).
Kurallar:
- O ay alınan her FARKLI kitap 1 sayılır (aynı kitabın ikinci ödüncü sayılmaz).
- Alındığı gün geri verilen ödünç sayılmaz. Henüz iade edilmemiş ödünç sayılır.
- Eşitlikte sayıya ÖNCE ulaşan öndedir; o da eşitse kimliği küçük olan.
- Ay sınırı Türkiye saatine göredir. Tarihler veritabanında saat dilimsiz yazılır
  (`datetime.now().isoformat()`); sunucunun Türkiye saatinde çalıştığı varsayılır.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

# Türkiye 2016'dan beri yaz saati uygulamıyor, hep UTC+3 (standart kütüphane yeter).
TURKIYE_SAATI = timezone(timedelta(hours=3))

AY_ADLARI = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
             "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]

ILK_KAC = 3  # "Ayın Okuru" ve podyum
LISTEDE_KAC = 10  # sayfadaki satır sayısı


def turkiye_simdi() -> datetime:
    """Türkiye'de şu an (saat dilimsiz, veritabanındaki tarihlerle karşılaştırılabilir)."""
    return datetime.now(TURKIYE_SAATI).replace(tzinfo=None)


def ay_basi(gun: date) -> date:
    return gun.replace(day=1)


def sonraki_ay_basi(gun: date) -> date:
    if gun.month == 12:
        return date(gun.year + 1, 1, 1)
    return date(gun.year, gun.month + 1, 1)


def onceki_ay_basi(gun: date) -> date:
    return (ay_basi(gun) - timedelta(days=1)).replace(day=1)


def ay_metni(gun: date) -> str:
    """"Kasım 2026" gibi."""
    return f"{AY_ADLARI[gun.month - 1]} {gun.year}"


def gorunen_ad(ad_soyad: str | None) -> str | None:
    """"Ayşe Nur Kaya" → "Ayşe Nur K.": son kelimenin yalnız baş harfi. Boşsa None."""
    if ad_soyad is None:
        return None
    kelimeler = ad_soyad.split()
    if not kelimeler:
        return None
    if len(kelimeler) == 1:
        return kelimeler[0]
    return " ".join(kelimeler[:-1]) + " " + kelimeler[-1][0] + "."


def ayni_gun_iade_mi(alis_tarihi: str, iade_tarihi: str | None) -> bool:
    """Alındığı gün geri verilen ödünç mü? (ilk 10 karakter: "2026-12-05"). Böyle ödünç Okur
    Ligi'nde, okuma hedefinde ve rozetlerde sayılmaz; kural yalnız burada yazılıdır."""
    return iade_tarihi is not None and iade_tarihi[:10] == alis_tarihi[:10]


@dataclass
class OduncOzeti:
    """Sayım için bir ödüncün gereken alanları (Depo sorgudan doldurur)."""

    kullanici_id: int
    kitap_id: int
    alis_tarihi: str
    iade_tarihi: str | None


@dataclass
class OkurSayisi:
    kullanici_id: int
    kitap_sayisi: int
    ulasma: str  # bu sayıya ulaştığı an: sayılan kitapların ilk alınışlarının en sonuncusu


def ay_sayimi(oduncler: list[OduncOzeti], baslangic: date, bitis: date) -> list[OkurSayisi]:
    """[baslangic, bitis) aralığında (bir ay; okuma özetinde bir yıl da) alınan ödünçlerden kişi
    başına sayım: aralıkta alınan her FARKLI kitap 1, aynı gün iade sayılmaz. Sıralı döner
    (çok kitap önde, eşitse önce ulaşan, o da eşitse küçük kimlik)."""
    alt = baslangic.isoformat()
    ust = bitis.isoformat()
    # kullanıcı → kitap → o ay o kitabın sayılan ilk alınışı
    ilk_alis: dict[int, dict[int, str]] = {}
    for odunc in oduncler:
        if not (alt <= odunc.alis_tarihi < ust):
            continue
        if ayni_gun_iade_mi(odunc.alis_tarihi, odunc.iade_tarihi):
            continue
        kitaplar = ilk_alis.setdefault(odunc.kullanici_id, {})
        onceki = kitaplar.get(odunc.kitap_id)
        if onceki is None or odunc.alis_tarihi < onceki:
            kitaplar[odunc.kitap_id] = odunc.alis_tarihi

    sayimlar = [
        OkurSayisi(kullanici_id=kimlik, kitap_sayisi=len(kitaplar), ulasma=max(kitaplar.values()))
        for kimlik, kitaplar in ilk_alis.items()
    ]
    sayimlar.sort(key=lambda s: (-s.kitap_sayisi, s.ulasma, s.kullanici_id))
    return sayimlar
