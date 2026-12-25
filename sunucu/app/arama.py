"""Katalog araması (ek puan E4) için metin sadeleştirme. Dönüşüm YALNIZ burada yazılır:
hem arama yazısı (q) hem de veritabanındaki başlık + yazar bu fonksiyondan geçer
(veritabanında `sade` adıyla SQLite fonksiyonu olarak; bkz. veritabani.py)."""

import unicodedata


def sade_metin(metin: str | None) -> str | None:
    """Küçük harfe çevirir ve harflerin işaretlerini atar: ç→c, ğ→g, ı/İ→i, ö→o, ş→s, ü→u,
    şapkalı â/î/û → a/i/u. Böylece "KÜRK", "kürk" ve "kurk" aynı metne döner.

    NFD her işaretli harfi "harf + işaret" diye ayırır (ş = s + çengel); işaretler
    (`unicodedata.combining`) atılır. "İ".lower() "i + nokta" verir, nokta da böyle gider.
    Noktasız ı'nın ayrılacak işareti olmadığı için elle i yapılır.
    SQLite boş (NULL) değer gönderirse None döner.
    """
    if metin is None:
        return None
    ayrik = unicodedata.normalize("NFD", metin.lower())
    isaretsiz = "".join(harf for harf in ayrik if not unicodedata.combining(harf))
    return isaretsiz.replace("ı", "i")
