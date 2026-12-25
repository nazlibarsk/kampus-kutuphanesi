// Sunucudaki app/rotalar/kitaplar.py rotalarına karşılık gelen ön yüz fonksiyonları.

import type { Kitap, KitapDetay } from '../tipler.ts';
import { apiGet } from './istemci.ts';

// Katalogda bir sayfadaki kitap sayısı. Dönen liste bundan kısaysa son sayfadır.
export const SAYFA_BOYUTU = 20;

export interface KatalogSorgusu {
  kategori: string; // '' → tüm kategoriler
  sayfa: number;
}

// GET /kitaplar?kategori=&sayfa=&boyut= → Kitap[] (herkese açık).
// Sorgu dizesi URLSearchParams ile kurulur: "Bilgisayar & Yazılım" gibi
// & içeren değerler elle birleştirmede bozulurdu (ödev §1.7 Adım 4).
export function kitaplariGetir(
  { kategori, sayfa }: KatalogSorgusu,
  signal?: AbortSignal,
): Promise<Kitap[]> {
  const sorgu = new URLSearchParams({ sayfa: String(sayfa), boyut: String(SAYFA_BOYUTU) });
  if (kategori) {
    sorgu.set('kategori', kategori);
  }
  return apiGet<Kitap[]>(`/kitaplar?${sorgu.toString()}`, { signal });
}

// GET /kitaplar/{id} → kitap + nüshaları + rafta sayısı; yoksa ApiHatasi (404).
export function kitapGetir(id: number, signal?: AbortSignal): Promise<KitapDetay> {
  return apiGet<KitapDetay>(`/kitaplar/${id}`, { signal });
}
