// Öğrenci okul numarasıyla kaydolur ve giriş yapar. Kural sunucuyla aynı (KullaniciKayit:
// 6-12 rakam). Numara metin olarak tutulur; baştaki sıfırlar korunur (Number() kullanılmaz).
const OKUL_NO_DESENI = /^[0-9]{6,12}$/;

export const OKUL_NO_IPUCU = '6-12 rakam';
export const OKUL_NO_HATASI = 'Okul numarası 6-12 rakamdan oluşur.';

export function okulNumarasiGecerliMi(numara: string): boolean {
  return OKUL_NO_DESENI.test(numara);
}
