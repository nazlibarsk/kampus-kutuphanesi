// Sunucudaki app/rotalar/okur_ligi.py rotalarına karşılık gelen ön yüz fonksiyonları.
// Yalnız öğrenci (kütüphaneci 403, tokensiz 401); kim olduğu token'dan gelir.

import type { OkurLigi } from '../tipler.ts';
import { apiGet, apiPut } from './istemci.ts';

// GET /okur-ligi → bu ayın sıralaması ve geçen ayın ilk 3'ü.
export function okurLigiGetir(token: string | null, signal?: AbortSignal): Promise<OkurLigi> {
  return apiGet<OkurLigi>('/okur-ligi', { signal, token });
}

// PUT /okur-ligi/katilim → güncel lig. Katılmak için profil tam olmalı, değilse 409.
export function okurLigiKatilim(katiliyor: boolean, token: string | null): Promise<OkurLigi> {
  return apiPut<{ katiliyor: boolean }, OkurLigi>('/okur-ligi/katilim', { katiliyor }, { token });
}
