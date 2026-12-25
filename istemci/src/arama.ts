// Paneldeki "Ödünçlerde ara" kutusunun kuralları (yalnız istemci; liste sunucudan zaten tamamı gelir).

import type { Odunc } from './tipler.ts';

// Karşılaştırma için metni sadeleştirir: Türkçe küçük harf (İ → i, I → ı), sonra harflerin
// işaretleri atılır (ü → u, ş → s, ç → c, ö → o, ğ → g; NFD harfi ve işaretini ayırır) ve
// noktasız ı da i sayılır. Böylece "kurk", "KÜRK" ve "Kürk" aynı metne döner.
export function aramaMetni(metin: string): string {
  return metin
    .toLocaleLowerCase('tr-TR')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/ı/g, 'i');
}

// Bu kadar ya da daha çok rakam yazılınca kitap adı ve öğrenci numarası da aranır.
const GENIS_RAKAM_ARAMASI = 3;

// Arama yazısı ödünçle eşleşiyor mu?
// - Yalnız rakamsa üye no'su tam o sayı olanlar her zaman gelir (Number("000002") = 2; "2" yazınca
//   12 ve 20 gelmez). Ayrıca:
//   - 1-2 rakam: başka bir şeye bakılmaz (yoksa "2" yazınca 260002 de gelirdi).
//   - 3+ rakam ve 0 ile başlamıyorsa: kitap adında geçenler ("1984") ve öğrenci numarası bu
//     rakamlarla başlayanlar ("26000" → 260001, 260002). Öğrenci numarası 0 ile başlamadığı için
//     "000002" gibi baştaki sıfırlarla yazılan yalnız üye no'yu bulur (kartta 6 haneye tamamlanan numara).
//   Barkod rakamla aranmaz (barkodlar harfle başlar: "b002").
// - Değilse: kitap adı, barkod ya da öğrenci numarası içinde geçen (büyük/küçük harf ve
//   Türkçe işaretler fark etmez).
export function oduncAramayaUyar(odunc: Odunc, arama: string): boolean {
  const yazi = arama.trim();
  if (yazi === '') return true;
  if (/^[0-9]+$/.test(yazi)) {
    if (Number(yazi) === odunc.kullaniciId) return true;
    if (yazi.length < GENIS_RAKAM_ARAMASI || yazi.startsWith('0')) return false;
    return odunc.kitapBaslik.includes(yazi) || odunc.kullaniciAdi.startsWith(yazi);
  }
  const aranan = aramaMetni(yazi);
  return [odunc.kitapBaslik, odunc.barkod, odunc.kullaniciAdi].some((alan) => aramaMetni(alan).includes(aranan));
}
