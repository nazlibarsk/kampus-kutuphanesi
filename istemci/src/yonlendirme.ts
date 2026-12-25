// Yalnız uygulama içi yol kabul edilir ('/' ile başlar, '//' ile başlamaz);
// aksi halde null. Böylece başka bir siteye yönlendirme yapılamaz (açık yönlendirme).
// Giriş sayfası ve Profilim ("geldiği sayfaya dön") kullanır.
export function guvenliHedef(yer: unknown): string | null {
  return typeof yer === 'string' && yer.startsWith('/') && !yer.startsWith('//') ? yer : null;
}
