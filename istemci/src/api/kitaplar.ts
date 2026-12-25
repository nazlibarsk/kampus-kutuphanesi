// Sunucudaki app/rotalar/kitaplar.py rotalarına karşılık gelen ön yüz fonksiyonları.

import type { Kitap } from '../tipler.ts';
import { apiGet } from './istemci.ts';

// GET /kitaplar → Kitap[] (herkese açık). Sunucu varsayılan olarak
// 1. sayfayı, 20 kitap döndürür. Kategori ve sayfa parametreleri
// Adım 11'de URLSearchParams ile eklenecek.
export function kitaplariGetir(signal?: AbortSignal): Promise<Kitap[]> {
  return apiGet<Kitap[]>('/kitaplar', { signal });
}
