// Genel amaçlı, tiplenmiş fetch sarmalayıcıları — HER varlık modülü
// (auth.ts, kitaplar.ts, oduncler.ts, rezervasyonlar.ts) bu dosyadaki fonksiyonların
// ÜZERİNE kurulur, kendi başına fetch/response.ok/response.json() adımlarını
// TEKRARLAMAZ.

// FastAPI sunucusunun adresi tek bir sabitte tutulur; HER fetch çağrısı bu
// sabiti kullanır. (İpucu: gerçek projelerde bu adres bir .env dosyasından
// okunur — ortam değişkeni ile yapılandırma Hf.12'nin konusudur.)
export const TABAN_URL = 'http://127.0.0.1:8000';

// response.ok false olduğunda apiGet/apiPost bu sınıftan bir örnek fırlatır;
// çağıran kod `e instanceof ApiHatasi && e.status === 409` gibi durum
// koduna göre ayrım yapabilir.
export class ApiHatasi extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, detail: unknown) {
    super('İşlem yapılamadı. Tekrar dene.');
    this.name = 'ApiHatasi';
    this.status = status;
    this.detail = detail;
  }
}

// Bir hatayı ekranda gösterilecek Türkçe metne çevirir (panel formları kullanır).
// Sunucunun detail metni varsa o; Pydantic 422 listesi gelirse sabit metin;
// ağ hatası vb. için Error mesajı.
export function hataMetni(e: unknown): string {
  if (e instanceof ApiHatasi) {
    return typeof e.detail === 'string' ? e.detail : 'Girdiğin bilgileri kontrol et.';
  }
  return e instanceof Error ? e.message : 'Beklenmeyen bir hata oluştu.';
}

interface IstekSecenekleri {
  signal?: AbortSignal;
  // Hf.10: verilirse Authorization: Bearer başlığı EKLENİR. Token BİLEREK
  // bir modül-düzeyi (global) değişkende TUTULMAZ — her çağıran kod
  // useOturum()'dan okuduğu token'ı AÇIKÇA geçirir (hangi isteğin KİMİN
  // kimliğiyle gittiği izlenebilir kalır).
  token?: string | null;
}

function yetkiBasligi(token?: string | null): Record<string, string> {
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export const SUNUCUYA_ULASILAMADI = 'Sunucuya ulaşılamadı. Biraz sonra tekrar dene.';

// Tüm istekler buradan geçer. fetch yalnız AĞ hatasında (sunucu kapalı,
// bağlantı yok) reddeder; tarayıcının İngilizce "Failed to fetch" mesajı
// yerine Türkçe bir mesaj fırlatılır. İptal edilen istek (AbortError) hata
// sayılmaz: olduğu gibi yeniden fırlatılır, useVeri onu sessizce yok sayar.
export async function istekGonder(yol: string, ayarlar: RequestInit): Promise<Response> {
  try {
    return await fetch(`${TABAN_URL}${yol}`, ayarlar);
  } catch (hata) {
    if (hata instanceof DOMException && hata.name === 'AbortError') {
      throw hata;
    }
    throw new Error(SUNUCUYA_ULASILAMADI);
  }
}

// Metin nokta, soru ya da ünlem işaretiyle bitmiyorsa sonuna nokta koyar.
export function noktali(metin: string): string {
  const temiz = metin.trim();
  return temiz === '' || /[.!?…]$/.test(temiz) ? temiz : `${temiz}.`;
}

export async function cevabiIsle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    // response.ok false olsa da bu bir AĞ hatası DEĞİLDİR — sunucu bir
    // cevap ÜRETMİŞTİR (401/403/404/409/422 vb.). FastAPI gövdesi {"detail": ...}
    // biçimindedir; ApiHatasi'na gövdenin TAMAMI değil, içindeki detail konur.
    // HTTPException'da detail Türkçe metindir; Pydantic 422'de bir listedir
    // (çağıran kod typeof === 'string' ile daraltır, liste için sabit metin gösterir).
    const govde: unknown = await response.json().catch(() => null);
    const detail =
      typeof govde === 'object' && govde !== null && 'detail' in govde ? govde.detail : govde;
    // Kural: sunucu mesajları noktasız gelir, ekrandaki cümleler noktalıdır.
    // Nokta tek yerde, burada eklenir; böylece her sayfa aynı biçimi gösterir.
    throw new ApiHatasi(response.status, typeof detail === 'string' ? noktali(detail) : detail);
  }
  if (response.status === 204) {
    // 204 No Content: gövde YOKTUR, response.json() çağırmak hata verir.
    return undefined as T;
  }
  return (await response.json()) as T;
}

export async function apiGet<T>(
  yol: string,
  { signal, token }: IstekSecenekleri = {},
): Promise<T> {
  const response = await istekGonder(yol, {
    signal,
    headers: yetkiBasligi(token),
  });
  return cevabiIsle<T>(response);
}

export async function apiPost<TIn, TOut>(
  yol: string,
  govde: TIn,
  { signal, token }: IstekSecenekleri = {},
): Promise<TOut> {
  const response = await istekGonder(yol, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...yetkiBasligi(token) },
    body: JSON.stringify(govde),
    signal,
  });
  return cevabiIsle<TOut>(response);
}

// PUT: kaydın TAMAMI gönderilir (PUT /kitaplar/{id}); kalıp apiPatch ile aynı.
export async function apiPut<TIn, TOut>(
  yol: string,
  govde: TIn,
  { signal, token }: IstekSecenekleri = {},
): Promise<TOut> {
  const response = await istekGonder(yol, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json', ...yetkiBasligi(token) },
    body: JSON.stringify(govde),
    signal,
  });
  return cevabiIsle<TOut>(response);
}

export async function apiPatch<TIn, TOut>(
  yol: string,
  govde: TIn,
  { signal, token }: IstekSecenekleri = {},
): Promise<TOut> {
  const response = await istekGonder(yol, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json', ...yetkiBasligi(token) },
    body: JSON.stringify(govde),
    signal,
  });
  return cevabiIsle<TOut>(response);
}

export async function apiDelete(
  yol: string,
  { signal, token }: IstekSecenekleri = {},
): Promise<void> {
  const response = await istekGonder(yol, {
    method: 'DELETE',
    signal,
    headers: yetkiBasligi(token),
  });
  await cevabiIsle<void>(response);
}
