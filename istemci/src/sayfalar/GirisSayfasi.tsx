import { useState, type FormEvent } from 'react';
import { Link, Navigate, useLocation } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import { ApiHatasi } from '../api/istemci.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';

// Bu sayfaya yönlendirenlerin bıraktığı bilgi (useLocation().state):
// KorumaliRota → geldigiYer; KayitSayfasi → bilgi + kullaniciAdi.
interface GirisDurumu {
  geldigiYer?: unknown;
  bilgi?: unknown;
  kullaniciAdi?: unknown;
}

// Yalnız uygulama içi yol kabul edilir ('/' ile başlar, '//' ile başlamaz);
// aksi halde katalog. Böylece başka bir siteye yönlendirme yapılamaz.
function guvenliHedef(yer: unknown): string {
  return typeof yer === 'string' && yer.startsWith('/') && !yer.startsWith('//') ? yer : '/';
}

export function GirisSayfasi() {
  const konum = useLocation();
  const durum = (konum.state ?? {}) as GirisDurumu;
  const { kullanici, yukleniyor, girisYap, sureDoldu } = useOturum();
  const [kullaniciAdi, setKullaniciAdi] = useState(
    typeof durum.kullaniciAdi === 'string' ? durum.kullaniciAdi : '',
  );
  const [sifre, setSifre] = useState('');
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);

  if (yukleniyor) {
    return <Yukleniyor />;
  }
  // Giriş yapılmışsa (önceden ya da az önce bu formla) hedefe git: geldiği
  // korumalı sayfa ya da katalog. Yönlendirme yalnız burada yapılır.
  if (kullanici) {
    return <Navigate to={guvenliHedef(durum.geldigiYer)} replace />;
  }

  async function submitEt(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (gonderiliyor) return; // çift gönderime karşı
    setHata(null);
    setGonderiliyor(true);
    try {
      await girisYap(kullaniciAdi, sifre);
      // Başarılı: kullanici dolar, sayfa yeniden çizilir ve yukarıdaki Navigate
      // yönlendirir. Düğme kapalı kalır (sayfa zaten kapanıyor).
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        setHata('Kullanıcı adı ya da şifre hatalı.');
      } else if (e instanceof ApiHatasi) {
        setHata('Giriş yapılırken bir hata oluştu. Lütfen tekrar deneyin.');
      } else {
        // Ağ hatası: istekGonder'in Türkçe mesajı ("Sunucuya ulaşılamadı…")
        setHata(e instanceof Error ? e.message : 'Beklenmeyen bir hata oluştu.');
      }
      setGonderiliyor(false);
    }
  }

  return (
    <section className="bolum">
      <h2>Giriş Yap</h2>
      {sureDoldu && <p className="sayfa-hata" role="alert">Oturumunuzun süresi doldu, lütfen tekrar giriş yapın.</p>}
      {typeof durum.bilgi === 'string' && <p className="bilgi" role="status">{durum.bilgi}</p>}
      <form className="oturum-form" onSubmit={submitEt}>
        <label>
          Kullanıcı adı
          <input
            type="text"
            autoComplete="username"
            required
            value={kullaniciAdi}
            onChange={(e) => setKullaniciAdi(e.target.value)}
          />
        </label>
        <label>
          Şifre
          <input
            type="password"
            autoComplete="current-password"
            required
            value={sifre}
            onChange={(e) => setSifre(e.target.value)}
          />
        </label>
        {hata && <p className="hata" role="alert">{hata}</p>}
        <button type="submit" disabled={gonderiliyor}>
          {gonderiliyor ? 'Giriş yapılıyor…' : 'Giriş Yap'}
        </button>
      </form>
      <p>
        Hesabınız yok mu? <Link to="/kayit">Kayıt olun</Link>
      </p>
    </section>
  );
}
