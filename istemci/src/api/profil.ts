// Sunucudaki app/rotalar/profil.py rotalarına karşılık gelen ön yüz fonksiyonları.
// Yalnız üye; kimin profili olduğu token'dan gelir (yolda kimlik yok).

import type { Profil } from '../tipler.ts';
import { apiGet, apiPut } from './istemci.ts';

// PUT gövdesi: beş alan birlikte gider; boş bırakılan null (sunucu siler). Öğrenci numarası
// gönderilmez: kayıttaki öğrenci numarasıdır, sunucu gövdede gelse de yok sayar.
// Fakülte, bölüm ve sınıf GET /secenekler listesinden; uymazsa sunucu 422 döner.
export interface ProfilGirdisi {
  adSoyad: string | null;
  fakulte: string | null;
  bolum: string | null;
  sinif: string | null;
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

// PUT /profil/sifre → 204. Mevcut şifre yanlışsa 400 (401 değil: oturum kapanmasın),
// yeni şifre 72 bayttan uzunsa 422. "Tekrar" alanı gönderilmez, yalnız ön yüzde karşılaştırılır.
export function sifreDegistir(mevcutSifre: string, yeniSifre: string, token: string | null): Promise<void> {
  return apiPut<{ mevcutSifre: string; yeniSifre: string }, void>(
    '/profil/sifre',
    { mevcutSifre, yeniSifre },
    { token },
  );
}
