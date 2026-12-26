// Geçici şifre üretici (kütüphaneci paneli, "Öğrenci şifresi").
// Şifreyi tarayıcı üretir, sunucuya gönderir; sunucu yalnız bcrypt özetini saklar ve
// şifreyi hiçbir cevapta geri göndermez (204).
//
// Kütüphaneci şifreyi öğrenciye söyleyeceği için birbirine benzeyen karakterler
// (0/O/o, 1/l/I/i) alfabede yok: 55 karakter, 12 harf.
export const GECICI_SIFRE_HARFLERI = 'abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789';
export const GECICI_SIFRE_UZUNLUGU = 12;

// crypto.getRandomValues tahmin edilemez sayı verir (Math.random bunun için uygun değil).
// Dengeli seçim: bir bayt 0-255 arasıdır; 256, 55'e tam bölünmediği için `bayt % 55`
// ilk harfleri biraz daha sık seçerdi. Bu yüzden 220'den (55 × 4) büyük ya da eşit
// baytlar atılır, kalanlar her harfi eşit olasılıkla seçer.
export function geciciSifreUret(): string {
  const harfSayisi = GECICI_SIFRE_HARFLERI.length;
  const sinir = 256 - (256 % harfSayisi); // 220
  let sifre = '';
  while (sifre.length < GECICI_SIFRE_UZUNLUGU) {
    const baytlar = crypto.getRandomValues(new Uint8Array(GECICI_SIFRE_UZUNLUGU));
    for (const bayt of baytlar) {
      if (bayt < sinir && sifre.length < GECICI_SIFRE_UZUNLUGU) {
        sifre += GECICI_SIFRE_HARFLERI[bayt % harfSayisi];
      }
    }
  }
  return sifre;
}
