// Code 39 barkodu (paket yok). Her karakter 9 öğedir: çubuk, boşluk, çubuk, boşluk,
// çubuk, boşluk, çubuk, boşluk, çubuk. "1" geniş, "0" dar öğe demektir; her karakterde
// 3 öğe geniştir. Harf ve rakamlarda 2 geniş çubuk (değer, ağırlıklar 1-2-4-7-0) +
// 1 geniş boşluk (grubu seçer: 1. boşluk U-Z - . boşluk *, 2. rakamlar, 3. A-J, 4. K-T);
// $ / + % karakterlerinde çubukların hepsi dar, 4 boşluğun 3'ü geniş.
// Tablo Wikipedia "Code 39" ham tablosundan okunup standartla karşılaştırıldı ve
// kurallarla çözen, üretilen barkodu geri okuyan bir Node betiğiyle denetlendi.
// Code 39 yalnız BÜYÜK harf bilir; küçük harf, Türkçe harf vb. tabloda yoktur.
export const CODE39: Record<string, string> = {
  '0': '000110100', '1': '100100001', '2': '001100001', '3': '101100000', '4': '000110001',
  '5': '100110000', '6': '001110000', '7': '000100101', '8': '100100100', '9': '001100100',
  A: '100001001', B: '001001001', C: '101001000', D: '000011001', E: '100011000',
  F: '001011000', G: '000001101', H: '100001100', I: '001001100', J: '000011100',
  K: '100000011', L: '001000011', M: '101000010', N: '000010011', O: '100010010',
  P: '001010010', Q: '000000111', R: '100000110', S: '001000110', T: '000010110',
  U: '110000001', V: '011000001', W: '111000000', X: '010010001', Y: '110010000',
  Z: '011010000', '-': '010000101', '.': '110000100', ' ': '011000100',
  $: '010101000', '/': '010100010', '+': '010001010', '%': '000101010',
  '*': '010010100', // yalnız başlangıç/bitiş işareti; metnin içinde kullanılamaz
};

// Metin barkoda çevrilebilir mi? Boş değil, "*" içermiyor ve her karakter tabloda.
// Değilse (ör. "b-1", "Ş1") Barkod bileşeni çubuk çizmez, yalnız metin gösterilir.
export function code39Destekler(metin: string): boolean {
  return metin.length > 0 && metin.split('').every((k) => k !== '*' && CODE39[k] !== undefined);
}

export const DAR = 2; // dar öğe genişliği (birim)
export const GENIS = 5; // geniş öğe genişliği (oran 2.5; standart 2–3 arası)
export const KARAKTER_ARASI = 2; // karakterler arası dar boşluk
export const KENAR_BOSLUGU = 20; // iki yandaki sessiz bölge (10 dar öğe)

export interface Cubuk {
  x: number;
  genislik: number;
}

// Üye numarası 6 haneye tamamlanır: 2 → "000002". Barkod sabit değil, numaradan üretilir.
export function uyeNumarasiMetni(id: number): string {
  return String(id).padStart(6, '0');
}

// Metni başına ve sonuna "*" ekleyerek çubuklara çevirir. Yalnız siyah çubuklar
// döner; boşluklar beyaz zemindir. toplamGenislik iki yandaki kenar boşluğunu içerir.
export function code39Cubuklari(metin: string): { cubuklar: Cubuk[]; toplamGenislik: number } {
  const karakterler = `*${metin}*`.split('');
  const cubuklar: Cubuk[] = [];
  let x = KENAR_BOSLUGU;
  karakterler.forEach((karakter, sira) => {
    const desen = CODE39[karakter];
    if (desen === undefined) {
      throw new Error(`Code 39 tablosunda olmayan karakter: ${karakter}`);
    }
    desen.split('').forEach((oge, i) => {
      const genislik = oge === '1' ? GENIS : DAR;
      if (i % 2 === 0) cubuklar.push({ x, genislik }); // çift sıra çubuk, tek sıra boşluk
      x += genislik;
    });
    if (sira < karakterler.length - 1) x += KARAKTER_ARASI;
  });
  return { cubuklar, toplamGenislik: x + KENAR_BOSLUGU };
}
