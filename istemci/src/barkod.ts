// Code 39 barkodu (paket yok). Her karakter 9 öğedir: çubuk, boşluk, çubuk, boşluk,
// çubuk, boşluk, çubuk, boşluk, çubuk. "1" geniş, "0" dar öğe demektir; her karakterde
// 3 öğe geniştir (rakamlarda 2 geniş çubuk + 1 geniş boşluk).
// Tablo standarttan (ISO/IEC 16388; Wikipedia "Code 39" kuralları: çubuk ağırlıkları
// 1-2-4-7-0, rakam grubunda geniş boşluk 2. sırada, "*" son grupta) alındı ve
// betikle denetlendi. Yalnız ihtiyacımız olan karakterler: 0-9 ve başlangıç/bitiş "*".
export const CODE39: Record<string, string> = {
  '0': '000110100',
  '1': '100100001',
  '2': '001100001',
  '3': '101100000',
  '4': '000110001',
  '5': '100110000',
  '6': '001110000',
  '7': '000100101',
  '8': '100100100',
  '9': '001100100',
  '*': '010010100',
};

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
