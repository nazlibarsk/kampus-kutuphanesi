// Sunucudaki app/rotalar/nushalar.py rotalarına karşılık gelen ön yüz fonksiyonları.
// (Nüsha EKLEME kitabın altında olduğu için api/kitaplar.ts → nushaEkle.)

import type { Nusha, NushaIslemSonucu } from '../tipler.ts';
import { apiDelete, apiGet, apiPatch } from './istemci.ts';

// GET /nushalar?barkod=... (yalnız kütüphaneci) → Nusha; yoksa 404
// "Bu barkodla nüsha bulunamadı". Ödünç ve iade formları önce bununla nüshayı bulur.
// Sorgu dizesi URLSearchParams ile kurulur (barkoddaki özel karakterler bozulmasın).
export function nushaBarkodlaGetir(barkod: string, token: string | null): Promise<Nusha> {
  const sorgu = new URLSearchParams({ barkod });
  return apiGet<Nusha>(`/nushalar?${sorgu.toString()}`, { token });
}

// PATCH gövdesi: yalnız 'rafta' ya da 'kayip' ('oduncte'ye yalnız ödünç verme geçirir).
export interface NushaGuncelleGirdisi {
  durum: 'rafta' | 'kayip';
}

// PATCH /nushalar/{id} (yalnız kütüphaneci) → güncel NushaIslemSonucu.
// Rafa konan nüsha kitabı bekleyen ilk kişiye ayrılır: ayrilanOgrenciNo dolu.
// 409: "Nüsha ödünçte, önce iade alınmalı"; 404: "Nüsha bulunamadı".
export function nushaDurumuDegistir(
  id: number,
  girdi: NushaGuncelleGirdisi,
  token: string | null,
): Promise<NushaIslemSonucu> {
  return apiPatch<NushaGuncelleGirdisi, NushaIslemSonucu>(`/nushalar/${id}`, girdi, { token });
}

// DELETE /nushalar/{id} (yalnız kütüphaneci) → 204.
// 409: "Nüsha ödünçte, önce iade alınmalı".
export function nushaSil(id: number, token: string | null): Promise<void> {
  return apiDelete(`/nushalar/${id}`, { token });
}
