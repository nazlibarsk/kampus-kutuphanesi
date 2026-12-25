// Sunucudaki app/rotalar/oduncler.py rotalarına karşılık gelen ön yüz fonksiyonları.

import type { Odunc } from '../tipler.ts';
import { apiGet } from './istemci.ts';

// GET /oduncler/benim → giriş yapan kullanıcının tüm ödünçleri (iade edilmişler dahil),
// en yeni üstte. Kullanıcı kimliği token'dan gelir; 401'de ApiHatasi.
export function benimOdunclerimiGetir(
  token: string | null,
  signal?: AbortSignal,
): Promise<Odunc[]> {
  return apiGet<Odunc[]>('/oduncler/benim', { signal, token });
}
