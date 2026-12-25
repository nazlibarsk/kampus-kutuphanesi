// Sunucudaki app/rotalar/rezervasyonlar.py rotalarına karşılık gelen ön yüz fonksiyonları.

import type { Rezervasyon } from '../tipler.ts';
import { apiPost } from './istemci.ts';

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
