import type { Odunc } from './tipler.ts';

// Sunucu tarihleri Python isoformat() ile gönderir: "2027-01-04T19:46:21.634436".
// JS'nin tarih biçimi en çok milisaniye (3 hane) tanımlar; bazı tarayıcılar 6 haneyi
// okuyamaz. Bu yüzden ilk 23 karakter ("…:21.634") alınır. Saat dilimi yazılmadığı
// için iki taraf da yerel saat kabul edilir (sunucu datetime.now() kullanır).
function tarihOku(iso: string): Date {
  return new Date(iso.slice(0, 23));
}

// Ödevin tanımı (§1.7 Adım 5), sunucudakiyle aynı: aktif ve son iade tarihi geçmiş.
// Hesabım ve Kütüphaneci Paneli bu fonksiyonu kullanır.
export function gecikmisMi(odunc: Odunc): boolean {
  return odunc.durum === 'aktif' && tarihOku(odunc.sonIadeTarihi) < new Date();
}

// Ekranda gün olarak gösterim: "05.12.2026" (tarayıcının kendi tr-TR biçimi).
export function tarihGoster(iso: string): string {
  return tarihOku(iso).toLocaleDateString('tr-TR');
}
