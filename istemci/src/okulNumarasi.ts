// Öğrenci, öğrenci numarasıyla kaydolur ve giriş yapar. Kural sunucuyla aynı (KullaniciKayit):
// tam 6 rakam ve 0 ile başlamaz. 0 ile başlamaz, çünkü öğrenci kartındaki üye numarası
// sıfırla doldurulur (ör. 000002); ikisi karışmasın.
const OKUL_NO_DESENI = /^[1-9][0-9]{5}$/;

export const OKUL_NO_UZUNLUGU = 6;
export const OKUL_NO_IPUCU = '6 rakam';
export const OKUL_NO_HATASI = 'Öğrenci numarası 6 rakamdan oluşur ve 0 ile başlamaz.';

export function okulNumarasiGecerliMi(numara: string): boolean {
  return OKUL_NO_DESENI.test(numara);
}
