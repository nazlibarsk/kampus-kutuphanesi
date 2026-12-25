// Sunucudaki app/rotalar/secenekler.py rotasına karşılık gelen ön yüz fonksiyonu.

import type { ProfilSecenekleri } from '../tipler.ts';
import { apiGet } from './istemci.ts';

// GET /secenekler → fakülteler (bölümleriyle) ve sınıflar. Giriş gerekmez.
export function seceneklerGetir(signal?: AbortSignal): Promise<ProfilSecenekleri> {
  return apiGet<ProfilSecenekleri>('/secenekler', { signal });
}
