// Sunucudaki app/rotalar/auth.py rotalarına karşılık gelen ön yüz fonksiyonları.

import type { Kullanici } from '../tipler.ts';
import { apiPost, cevabiIsle, istekGonder } from './istemci.ts';

export interface TokenCevabi {
  accessToken: string;
  tokenType: string;
}

// POST /auth/token: OAuth2 password akışı JSON değil FORM gövdesi ister
// (username/password). Ağ hatası ve 401 diğer isteklerle aynı yoldan işlenir:
// istekGonder + cevabiIsle. Bu fonksiyon çıkış YAPMAZ; 401'i çağıran sayfa ele alır.
export async function girisYap(kullaniciAdi: string, sifre: string): Promise<TokenCevabi> {
  const response = await istekGonder('/auth/token', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({ username: kullaniciAdi, password: sifre }),
  });
  // Token modeli sunucuda bilerek snake_case (access_token); burada camelCase'e çevrilir.
  const veri = await cevabiIsle<{ access_token: string; token_type: string }>(response);
  return { accessToken: veri.access_token, tokenType: veri.token_type };
}

export interface KullaniciKayitGirdisi {
  kullaniciAdi: string;
  sifre: string;
}

// POST /auth/kayit → 201 Kullanici; kullanıcı adı alınmışsa 409.
export function kayitOl(girdi: KullaniciKayitGirdisi): Promise<Kullanici> {
  return apiPost<KullaniciKayitGirdisi, Kullanici>('/auth/kayit', girdi);
}
