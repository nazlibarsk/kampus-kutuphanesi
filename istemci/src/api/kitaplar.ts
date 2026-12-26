// Sunucudaki app/rotalar/kitaplar.py rotalarına karşılık gelen ön yüz fonksiyonları.

import type { Kitap, KitapDetay, KitapListeOgesi, NushaIslemSonucu } from '../tipler.ts';
import { apiDelete, apiGet, apiPost, apiPut } from './istemci.ts';

// Katalogda bir sayfadaki kitap sayısı. Dönen liste bundan kısaysa son sayfadır.
export const SAYFA_BOYUTU = 20;

// Adresteki ?sayfa= değeri pozitif tam sayı değilse (abc, 0, -2, boş) 1 sayılır;
// böylece sunucuya 422 alacak bir istek gitmez. Katalog ve panelin "Kitaplar" sekmesi kullanır.
export function sayfaNumarasi(deger: string | null): number {
  const sayi = Number(deger);
  return Number.isInteger(sayi) && sayi >= 1 ? sayi : 1;
}

// POST /kitaplar ve PUT /kitaplar/{id} gövdesi
export interface KitapOlusturGirdisi {
  baslik: string;
  yazar: string;
  isbn: string;
  yayinYili: number;
  kategori: string;
  ozet: string | null; // boş bırakılırsa null (PUT tam değiştirir: null özeti siler)
  // "YYYY-AA-GG" ya da null. PUT tam değiştirdiği için HER ZAMAN gönderilir (yoksa tarih silinirdi).
  // Bugünden önce 422 (değişmediyse kalabilir); nüshası olan kitaba 409.
  beklenenTarih: string | null;
}

// Arama yazısının en çok uzunluğu (sunucudaki Query(max_length=100) ile aynı)
export const ARAMA_SINIRI = 100;

export interface KatalogSorgusu {
  kategori: string; // '' → tüm kategoriler
  sayfa: number;
  q?: string; // E4 metin araması (başlık ya da yazar); boşsa gönderilmez
}

// GET /kitaplar?kategori=&q=&sayfa=&boyut= → KitapListeOgesi[] (herkese açık; nüsha sayılarıyla).
// Sorgu dizesi URLSearchParams ile kurulur: "Bilgisayar & Yazılım" gibi
// & içeren değerler elle birleştirmede bozulurdu (ödev §1.7 Adım 4).
export function kitaplariGetir(
  { kategori, sayfa, q }: KatalogSorgusu,
  signal?: AbortSignal,
): Promise<KitapListeOgesi[]> {
  const sorgu = new URLSearchParams({ sayfa: String(sayfa), boyut: String(SAYFA_BOYUTU) });
  if (kategori) {
    sorgu.set('kategori', kategori);
  }
  if (q && q.trim()) {
    sorgu.set('q', q.trim());
  }
  return apiGet<KitapListeOgesi[]>(`/kitaplar?${sorgu.toString()}`, { signal });
}

// GET /kitaplar/yakinda (yalnız kütüphaneci) → yakında gelecek kitaplar (beklenen tarihi dolu,
// hiç nüshası yok), en yakın tarih üstte.
export function yakindaGelecekleriGetir(token: string | null, signal?: AbortSignal): Promise<Kitap[]> {
  return apiGet<Kitap[]>('/kitaplar/yakinda', { signal, token });
}

// GET /kitaplar/oneri?kategori=&haric= → "Bugün ne okusam?": rafta, kimseye ayrılmamış nüshası olan
// rastgele bir kitap (kitap detayıyla aynı cevap; herkese açık). haric: son gösterilen kitap, tekrar
// gelmez (uygun tek kitap oysa yine o gelir). Uygun kitap yoksa ApiHatasi 404.
export function kitapOnerisiGetir(
  kategori: string,
  haric: number | null,
  signal?: AbortSignal,
): Promise<KitapDetay> {
  const sorgu = new URLSearchParams();
  if (kategori) sorgu.set('kategori', kategori);
  if (haric !== null) sorgu.set('haric', String(haric));
  const metin = sorgu.toString();
  return apiGet<KitapDetay>(`/kitaplar/oneri${metin ? `?${metin}` : ''}`, { signal });
}

// GET /kitaplar/{id} → kitap + nüshaları + rafta sayısı; yoksa ApiHatasi (404).
export function kitapGetir(id: number, signal?: AbortSignal): Promise<KitapDetay> {
  return apiGet<KitapDetay>(`/kitaplar/${id}`, { signal });
}

// POST /kitaplar (yalnız kütüphaneci) → 201 Kitap; 409 "Bu ISBN zaten kayıtlı".
export function kitapEkle(girdi: KitapOlusturGirdisi, token: string | null): Promise<Kitap> {
  return apiPost<KitapOlusturGirdisi, Kitap>('/kitaplar', girdi, { token });
}

// PUT /kitaplar/{id} (yalnız kütüphaneci) → güncel Kitap; tüm alanlar gönderilir.
// 404: "Kitap bulunamadı"; 409: "Bu ISBN zaten kayıtlı".
export function kitapGuncelle(
  id: number,
  girdi: KitapOlusturGirdisi,
  token: string | null,
): Promise<Kitap> {
  return apiPut<KitapOlusturGirdisi, Kitap>(`/kitaplar/${id}`, girdi, { token });
}

// DELETE /kitaplar/{id} (yalnız kütüphaneci) → 204; nüshaları da silinir.
// 409: "Bu kitabın ödünçteki nüshası var, silinemez".
export function kitapSil(id: number, token: string | null): Promise<void> {
  return apiDelete(`/kitaplar/${id}`, { token });
}

export interface NushaOlusturGirdisi {
  barkod: string;
}

// POST /kitaplar/{id}/nushalar (yalnız kütüphaneci) → 201 NushaIslemSonucu (durum 'rafta').
// Kitabı bekleyen varsa nüsha ona ayrılır: ayrilanOgrenciNo dolu. 409: "Bu barkod zaten kayıtlı".
export function nushaEkle(
  kitapId: number,
  girdi: NushaOlusturGirdisi,
  token: string | null,
): Promise<NushaIslemSonucu> {
  return apiPost<NushaOlusturGirdisi, NushaIslemSonucu>(`/kitaplar/${kitapId}/nushalar`, girdi, {
    token,
  });
}
