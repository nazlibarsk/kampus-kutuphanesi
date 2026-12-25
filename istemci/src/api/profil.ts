// Sunucudaki app/rotalar/profil.py rotalarına karşılık gelen ön yüz fonksiyonları.
// Yalnız üye; kimin profili olduğu token'dan gelir (yolda kimlik yok).

import type { Profil } from '../tipler.ts';
import { apiGet, apiPut } from './istemci.ts';

// PUT gövdesi: üç alan birlikte gider; boş bırakılan null (sunucu siler). Öğrenci numarası
// gönderilmez: kayıttaki okul numarasıdır, sunucu gövdede gelse de yok sayar.
export interface ProfilGirdisi {
  adSoyad: string | null;
  bolum: string | null;
  ePosta: string | null;
}

// GET /profil → kendi profili + tamam. Kütüphaneci 403, tokensiz 401.
export function profilGetir(token: string | null, signal?: AbortSignal): Promise<Profil> {
  return apiGet<Profil>('/profil', { signal, token });
}

// PUT /profil → güncel profil. Geçersiz değer 422.
export function profilGuncelle(girdi: ProfilGirdisi, token: string | null): Promise<Profil> {
  return apiPut<ProfilGirdisi, Profil>('/profil', girdi, { token });
}
