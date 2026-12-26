"""Rozetlerin veritabanından bağımsız hesabı (Hesabım'daki "Rozetlerin" kartı).

Rozetler saklanmaz: her istekte öğrencinin ödünç kayıtlarından hesaplanır (Depo sorgular).
Alındığı gün geri verilen ödünç hiçbir rozette sayılmaz (`okur_ligi.ayni_gun_iade_mi`, kural tek
yerde). Henüz iade edilmemiş ödünç "İlk kitap", "Tür gezgini" ve "Kitap kurdu"nda sayılır;
"Zamanında" yalnız iade edilmişlere bakar.
"""

from dataclasses import dataclass

from app.okur_ligi import ayni_gun_iade_mi


@dataclass
class RozetOduncu:
    """Rozet hesabı için bir ödüncün gereken alanları (Depo sorgudan doldurur)."""

    kitap_id: int
    kategori: str
    alis_tarihi: str
    son_iade_tarihi: str
    iade_tarihi: str | None


@dataclass
class RozetSayimi:
    kod: str
    ad: str
    sayi: int  # şu anki sayı (gerekeni geçebilir)
    gereken: int

    @property
    def kazanildi(self) -> bool:
        return self.sayi >= self.gereken


def rozet_sayimi(oduncler: list[RozetOduncu]) -> list[RozetSayimi]:
    """Dört rozet, ekrandaki sırayla: İlk kitap (1 ödünç), Zamanında (son iade gününü geçirmeden
    iade edilen 3 ödünç), Tür gezgini (3 farklı kategori), Kitap kurdu (10 farklı kitap)."""
    sayilanlar = [o for o in oduncler if not ayni_gun_iade_mi(o.alis_tarihi, o.iade_tarihi)]
    # Gün karşılaştırması (ilk 10 karakter): son iade günü içinde verilen zamanında sayılır
    # (Hesabım'daki okuma geçmişinin "Zamanında verdin" / "N gün geç verdin" etiketi de güne bakar).
    zamaninda = sum(
        1 for o in sayilanlar if o.iade_tarihi is not None and o.iade_tarihi[:10] <= o.son_iade_tarihi[:10]
    )
    return [
        RozetSayimi("ilk_kitap", "İlk kitap", len(sayilanlar), 1),
        RozetSayimi("zamaninda", "Zamanında", zamaninda, 3),
        RozetSayimi("tur_gezgini", "Tür gezgini", len({o.kategori for o in sayilanlar}), 3),
        RozetSayimi("kitap_kurdu", "Kitap kurdu", len({o.kitap_id for o in sayilanlar}), 10),
    ]
