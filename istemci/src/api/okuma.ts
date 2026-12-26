// Sunucudaki app/rotalar/okuma.py rotalarına karşılık gelen ön yüz fonksiyonları.
// Yalnız öğrenci (kütüphaneci 403, tokensiz 401); kim olduğu token'dan gelir.

import type { OkumaOzeti } from '../tipler.ts';
import { apiGet, apiPut } from './istemci.ts';

export const HEDEF_EN_AZ = 1;
export const HEDEF_EN_COK = 20; // sunucudaki AylikHedef ile aynı sınırlar

// GET /okuma → bu ayın hedefi, bu ay okunan ve dört rozet.
export function okumaOzetiGetir(token: string | null, signal?: AbortSignal): Promise<OkumaOzeti> {
  return apiGet<OkumaOzeti>('/okuma', { signal, token });
}

// PUT /okuma/hedef → güncel özet. null hedefi kaldırır.
export function aylikHedefKoy(aylikHedef: number | null, token: string | null): Promise<OkumaOzeti> {
  return apiPut<{ aylikHedef: number | null }, OkumaOzeti>('/okuma/hedef', { aylikHedef }, { token });
}
