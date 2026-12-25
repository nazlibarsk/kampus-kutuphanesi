import type { Odunc } from './tipler.ts';

// Sunucu tarihleri Python isoformat() ile gönderir: "2027-01-04T19:46:21.634436".
// JS'nin tarih biçimi en çok milisaniye (3 hane) tanımlar; bazı tarayıcılar 6 haneyi
// okuyamaz. Bu yüzden ilk 23 karakter ("…:21.634") alınır. Saat dilimi yazılmadığı
// için iki taraf da yerel saat kabul edilir (sunucu datetime.now() kullanır).
// Yalnız gün ("2027-01-05", kitabın beklenen tarihi) JS'de UTC gece yarısı okunur; yerel
// gün kaymasın diye saat eklenir ("2027-01-05T00:00" yerel saat sayılır).
function tarihOku(iso: string): Date {
  if (iso.length === 10) return new Date(`${iso}T00:00`);
  return new Date(iso.slice(0, 23));
}

// Bugünün yerel tarihi "YYYY-AA-GG" (tarih kutusunun min değeri; sunucu bugünden önceyi 422 yapar).
export function bugunMetni(): string {
  const bugun = new Date();
  const ay = String(bugun.getMonth() + 1).padStart(2, '0');
  const gun = String(bugun.getDate()).padStart(2, '0');
  return `${bugun.getFullYear()}-${ay}-${gun}`;
}

// Ödevin tanımı (§1.7 Adım 5), sunucudakiyle aynı: aktif ve son iade tarihi geçmiş.
// Hesabım ve Kütüphaneci Paneli bu fonksiyonu kullanır.
export function gecikmisMi(odunc: Odunc): boolean {
  return odunc.durum === 'aktif' && tarihOku(odunc.sonIadeTarihi) < new Date();
}

// Bugünden verilen tarihe kaç TAKVİM GÜNÜ var (saat önemsiz): 0 = bugün,
// pozitif = ileride, negatif = geçti. Her iki tarih yerel gün başına indirgenip
// Date.UTC ile karşılaştırılır; yaz saati geçişinde bir günün 23/25 saat olması
// sonucu bozmaz. Hesabım'daki "10 gün kaldı" / "7 gün gecikti" bu fonksiyondan.
export function gunFarki(iso: string): number {
  const hedef = tarihOku(iso);
  const bugun = new Date();
  const hedefGun = Date.UTC(hedef.getFullYear(), hedef.getMonth(), hedef.getDate());
  const bugunGun = Date.UTC(bugun.getFullYear(), bugun.getMonth(), bugun.getDate());
  return Math.round((hedefGun - bugunGun) / 86_400_000); // bir gün = 86 400 000 ms
}

// İki tarih arasındaki TAKVİM GÜNÜ farkı (bitiş − başlangıç). İkisi de gunFarki ile
// bugüne göre ölçülür; bugün iki tarafta da aynı olduğu için farkta kaybolur.
// Hesabım'daki okuma geçmişi kullanır ("10 gün sende kaldı", "3 gün geç verdin").
export function gunAraligi(baslangicIso: string, bitisIso: string): number {
  return gunFarki(bitisIso) - gunFarki(baslangicIso);
}

// Aktif ödüncün durum yazısı (Hesabım kartı ve ödünç ekranı). Gün farkı takvim gününe
// göre; gecikme kararı yine ödevin gecikmisMi tanımıyla verilir: aynı gün saati
// geçtiyse "Süresi bugün doldu". tur, rengi seçmek içindir (yazı her zaman var).
export function oduncDurumu(odunc: Odunc): { metin: string; tur: 'gecikmis' | 'songun' | 'kalan' } {
  const gun = gunFarki(odunc.sonIadeTarihi);
  if (gun < 0) return { metin: `${-gun} gün gecikti`, tur: 'gecikmis' };
  if (gun === 0) {
    return gecikmisMi(odunc)
      ? { metin: 'Süresi bugün doldu', tur: 'gecikmis' }
      : { metin: 'Bugün son gün', tur: 'songun' };
  }
  return { metin: `${gun} gün kaldı`, tur: 'kalan' };
}

// Alış ile son iade arasındaki sürenin ne kadarı geçti (0–1). Gecikmişse 1 (dolu çubuk).
export function gecenSureOrani(odunc: Odunc): number {
  const alis = tarihOku(odunc.alisTarihi).getTime();
  const son = tarihOku(odunc.sonIadeTarihi).getTime();
  if (son <= alis) return 1;
  const oran = (Date.now() - alis) / (son - alis);
  return Math.min(1, Math.max(0, oran));
}

// Ekranda gün olarak gösterim: "05.12.2026" (tarayıcının kendi tr-TR biçimi).
export function tarihGoster(iso: string): string {
  return tarihOku(iso).toLocaleDateString('tr-TR');
}
