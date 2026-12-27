// Sitenin görünen adı ve kısa cümlesi tek yerde. Klasör, paket, veritabanı ve API
// adları değişmedi (kampus-kutuphanesi, kutuphane.db ...); bu yalnız ekrandaki ad.
// Ekranda adı SiteAdi bileşeni basar (menü, giriş ekranı, öğrenci ve personel kartı); sekme başlığını
// main.tsx bu sabitten yazar (index.html'deki <title> yalnız JavaScript yüklenene kadar görünür).
export const SITE_ADI = 'KiTapÜs'; // kitap + kampüs; büyük K, T, Ü harfleri KTÜ'yü oluşturur
export const SITE_ADI_OKUNUS = 'Kitapüs'; // ekran okuyucunun okuduğu ad (harf harf değil, tek sözcük)
export const SITE_SLOGANI = "KTÜ'nün kitaplı hali."; // katalog başlığının altı ve giriş ekranı
export const KURUM_ADI = 'Kampüs Kütüphanesi'; // öğrenci kartında adın altında
