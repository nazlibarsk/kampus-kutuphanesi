// Sunucudaki app/rotalar/profil.py rotalarına karşılık gelen ön yüz fonksiyonları.
// Yalnız üye; kimin profili olduğu token'dan gelir (yolda kimlik yok).

import type { Profil } from '../tipler.ts';
import { apiGet, apiPut } from './istemci.ts';

// PUT gövdesi: dört alan birlikte gider; boş bırakılan null (sunucu siler).
export interface ProfilGirdisi {
  adSoyad: string | null;
  ogrenciNo: string | null;
  bolum: string | null;
  ePosta: string | null;
}

// GET /profil → kendi profili + tamam. Kütüphaneci 403, tokensiz 401.
export function profilGetir(token: string | null, signal?: AbortSignal): Promise<Profil> {
  return apiGet<Profil>('/profil', { signal, token });
}

// PUT /profil → güncel profil. Tekrar eden öğrenci no 409, geçersiz değer 422.
export function profilGuncelle(girdi: ProfilGirdisi, token: string | null): Promise<Profil> {
  return apiPut<ProfilGirdisi, Profil>('/profil', girdi, { token });
}
