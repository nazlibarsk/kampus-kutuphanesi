import { useState, type FormEvent } from 'react';
import { Link, Navigate, useNavigate } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import { KayitSonrasiGirisHatasi } from '../context/OturumContext.tsx';
import { ApiHatasi } from '../api/istemci.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { OturumKarti } from '../bilesenler/OturumKarti.tsx';

// Soldaki alandaki kurallar (sunucudaki ödünç kurallarıyla aynı: en çok 3 aktif ödünç, 14 gün)
const KAYIT_MADDELERI = [
  'Aynı anda en fazla 3 kitap ödünç al',
  'Her kitap 14 gün sende kalsın',
  'Rafta olmayan kitap için sıraya gir',
];

export function KayitSayfasi() {
  const { kullanici, yukleniyor, kayitOl } = useOturum();
  const navigate = useNavigate();
  const [kullaniciAdi, setKullaniciAdi] = useState('');
  const [sifre, setSifre] = useState('');
  // Yalnız ön yüzde karşılaştırılır; sunucuya gönderilmez.
  const [sifreTekrar, setSifreTekrar] = useState('');
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);

  if (yukleniyor) {
    return <Yukleniyor />;
  }
  // Giriş yapılmışsa (önceden ya da kayıt + otomatik girişle) kataloğa git.
  if (kullanici) {
    return <Navigate to="/" replace />;
  }

  async function submitEt(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (gonderiliyor) return; // çift gönderime karşı
    setHata(null);
    // Şifreler farklıysa sunucuya istek gitmez.
    if (sifre !== sifreTekrar) {
      setHata('Şifreler aynı değil.');
      return;
    }
    setGonderiliyor(true);
    try {
      await kayitOl(kullaniciAdi, sifre);
      // Başarılı: otomatik giriş yapıldı, yukarıdaki Navigate kataloğa götürür.
    } catch (e) {
      if (e instanceof KayitSonrasiGirisHatasi) {
        // Kayıt OLDU, yalnız otomatik giriş olmadı: giriş sayfasına bilgiyle git.
        // tur: 'uye' → giriş sayfası seçim ekranını atlayıp öğrenci formunu açar.
        navigate('/giris', {
          replace: true,
          state: { bilgi: 'Kaydınız oluşturuldu, lütfen giriş yapın.', kullaniciAdi, tur: 'uye' },
        });
        return;
      }
      if (e instanceof ApiHatasi && typeof e.detail === 'string') {
        // 409 "Bu kullanıcı adı zaten kayıtlı", 422 "Şifre en fazla 72 bayt olabilir"
        setHata(e.detail);
      } else if (e instanceof ApiHatasi) {
        setHata('Kayıt olurken bir hata oluştu. Lütfen tekrar deneyin.');
      } else {
        setHata(e instanceof Error ? e.message : 'Beklenmeyen bir hata oluştu.');
      }
      setGonderiliyor(false);
    }
  }

  return (
    <section className="bolum oturum-sayfasi">
      <OturumKarti
        renk="lacivert"
        desen="halka"
        baslik="Öğrenci Kaydı"
        aciklama="Hesabını oluştur, hemen kullanmaya başla."
        maddeler={KAYIT_MADDELERI}
      >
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
              autoComplete="new-password"
              required
              value={sifre}
              onChange={(e) => setSifre(e.target.value)}
            />
          </label>
          <label>
            Şifre (tekrar)
            <input
              type="password"
              autoComplete="new-password"
              required
              value={sifreTekrar}
              onChange={(e) => setSifreTekrar(e.target.value)}
            />
          </label>
          {hata && <p className="hata" role="alert">{hata}</p>}
          <button type="submit" disabled={gonderiliyor}>
            {gonderiliyor ? 'Kaydediliyor…' : 'Kayıt Ol'}
          </button>
        </form>
        <p className="oturum-alt">
          Zaten hesabınız var mı?{' '}
          {/* Kayıt sayfasından gelen öğrencidir: giriş sayfası doğrudan öğrenci formunu açar */}
          <Link to="/giris" state={{ tur: 'uye' }}>
            Giriş yapın
          </Link>
        </p>
      </OturumKarti>
    </section>
  );
}
