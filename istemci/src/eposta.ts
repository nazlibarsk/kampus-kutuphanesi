// Basit e-posta deseni (ad@alan.uzanti), sunucudaki profil e-postası deseniyle aynı.
// Personel girişi ve Profilim'deki e-posta kutusu kullanır (iki form da noValidate:
// tarayıcının kendi uyarısı yerine bu Türkçe mesaj görünür).
const EPOSTA_DESENI = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export const EPOSTA_HATASI = 'Geçerli bir e-posta yaz.';

export function epostaGecerliMi(metin: string): boolean {
  return EPOSTA_DESENI.test(metin);
}
