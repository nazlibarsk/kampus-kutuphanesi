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

// Arama yazısı ödünçle eşleşiyor mu?
// - Yalnız rakamsa: üye no'su tam o sayı olan (Number("000002") = 2; "2" yazınca 12 ve 20 gelmez)
//   ya da öğrenci numarası tam o numara olan ödünçler. Rakamlar kitap adı ve barkod içinde aranmaz,
//   yoksa "2" yazınca B002-1 ya da 260002 de gelirdi.
// - Değilse: kitap adı, barkod ya da öğrenci numarası içinde geçen (büyük/küçük harf ve
//   Türkçe işaretler fark etmez).
export function oduncAramayaUyar(odunc: Odunc, arama: string): boolean {
  const yazi = arama.trim();
  if (yazi === '') return true;
  if (/^[0-9]+$/.test(yazi)) {
    return Number(yazi) === odunc.kullaniciId || yazi === odunc.kullaniciAdi;
  }
  const aranan = aramaMetni(yazi);
  return [odunc.kitapBaslik, odunc.barkod, odunc.kullaniciAdi].some((alan) => aramaMetni(alan).includes(aranan));
}
