import { useOturum } from '../hooks/useOturum.ts';

// Giriş gerektirir (App'te KorumaliRota). Üye numarası = kullanıcı kimliği
// (token'daki sub); üye bunu ödünç alırken kütüphaneciye söyler.
// Ödünçler ve rezervasyonlar Adım 12'de eklenecek.
export function HesabimSayfasi() {
  const { kullanici } = useOturum();
  return (
    <section className="bolum">
      <h2>Hesabım</h2>
      <p>Üye numaranız: {kullanici?.id}</p>
    </section>
  );
}
