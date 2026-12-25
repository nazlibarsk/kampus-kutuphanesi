// Sunucudaki app/rotalar/rezervasyonlar.py rotalarına karşılık gelen ön yüz fonksiyonları.

import type { Rezervasyon } from '../tipler.ts';
import { apiDelete, apiGet, apiPost } from './istemci.ts';

export interface RezervasyonOlusturGirdisi {
  kitapId: number;
}

// POST /rezervasyonlar (yalnız üye) → 201 Rezervasyon.
// 409: "Bu kitabın rafta nüshası var, rezervasyon gerekmez" ya da "Zaten sıradasınız";
// 401: token yok/süresi dolmuş; 403: kütüphaneci; 404: kitap yok.
export function rezervasyonYap(
  girdi: RezervasyonOlusturGirdisi,
  token: string | null,
): Promise<Rezervasyon> {
  return apiPost<RezervasyonOlusturGirdisi, Rezervasyon>('/rezervasyonlar', girdi, { token });
}

// GET /rezervasyonlar/benim → kendi rezervasyonları (tüm durumlar), en yeni üstte.
export function benimRezervasyonlarimiGetir(
  token: string | null,
  signal?: AbortSignal,
): Promise<Rezervasyon[]> {
  return apiGet<Rezervasyon[]>('/rezervasyonlar/benim', { signal, token });
}

// GET /rezervasyonlar (yalnız kütüphaneci) → bütün bekliyor/hazir rezervasyonlar, sıra
// kuralıyla (önce gelen önde). Panelin "Takip" sekmesi kitap başına gruplar.
export function aktifRezervasyonlariGetir(
  token: string | null,
  signal?: AbortSignal,
): Promise<Rezervasyon[]> {
  return apiGet<Rezervasyon[]>('/rezervasyonlar', { signal, token });
}

// DELETE /rezervasyonlar/{id} → 204. Kayıt silinmez, durumu 'iptal' olur.
// 403: başkasının; 404: yok; 409: "Bu rezervasyon zaten kapanmış".
export function rezervasyonIptal(id: number, token: string | null): Promise<void> {
  return apiDelete(`/rezervasyonlar/${id}`, { token });
}
