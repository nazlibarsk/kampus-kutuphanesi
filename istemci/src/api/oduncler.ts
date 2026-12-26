// Sunucudaki app/rotalar/oduncler.py rotalarına karşılık gelen ön yüz fonksiyonları.

import type { IadeSonucu, Odunc } from '../tipler.ts';
import { apiGet, apiPost } from './istemci.ts';

// Sunucudaki kural (Z5): bir öğrencinin en çok 3 aktif ödüncü olur. Hesabım ve kitap sayfası kullanır.
export const ODUNC_LIMITI = 3;

export interface OduncOlusturGirdisi {
  nushaId: number;
  kullaniciId: number; // üye numarası
}

// GET /oduncler/benim → giriş yapan kullanıcının tüm ödünçleri (iade edilmişler dahil),
// en yeni üstte. Kullanıcı kimliği token'dan gelir; 401'de ApiHatasi.
export function benimOdunclerimiGetir(
  token: string | null,
  signal?: AbortSignal,
): Promise<Odunc[]> {
  return apiGet<Odunc[]>('/oduncler/benim', { signal, token });
}

// GET /oduncler (yalnız kütüphaneci) → tüm ödünçler, en yeni üstte.
// gecikmis true ise GET /oduncler?gecikmis=true → yalnız gecikmiş olanlar.
export function odunclerGetir(
  gecikmis: boolean,
  token: string | null,
  signal?: AbortSignal,
): Promise<Odunc[]> {
  const yol = gecikmis ? '/oduncler?gecikmis=true' : '/oduncler';
  return apiGet<Odunc[]>(yol, { signal, token });
}

// POST /oduncler (yalnız kütüphaneci) → 201 Odunc.
// 404: "Nüsha bulunamadı" / "Üye bulunamadı"; 422: "Ödünç yalnız üyeye verilebilir";
// 409: "Nüsha rafta değil" / "Ödünç limiti dolu" / "Nüsha zaten ödünçte" /
// "Bu nüsha sırada bekleyen 260001 için ayrıldı".
export function oduncVer(girdi: OduncOlusturGirdisi, token: string | null): Promise<Odunc> {
  return apiPost<OduncOlusturGirdisi, Odunc>('/oduncler', girdi, { token });
}

// POST /oduncler/{id}/iade (yalnız kütüphaneci) → IadeSonucu; nüsha rafa döner.
// Kitabı bekleyen varsa nüsha ilk sıradakine ayrılır: ayrilanOgrenciNo dolu.
// 404: "Ödünç bulunamadı"; 409: "Bu ödünç zaten iade edilmiş".
export function iadeAl(id: number, token: string | null): Promise<IadeSonucu> {
  return apiPost<Record<string, never>, IadeSonucu>(`/oduncler/${id}/iade`, {}, { token });
}

// E5: POST /oduncler/{id}/uzat (ödüncün sahibi) → güncel Odunc (son iade +7 gün, uzatildi true).
// 403 başkasının, 404 yok; 409: iade edilmiş / zaten uzatıldı / süresi geçmiş / bekleyen var.
export function sureUzat(id: number, token: string | null): Promise<Odunc> {
  return apiPost<Record<string, never>, Odunc>(`/oduncler/${id}/uzat`, {}, { token });
}
