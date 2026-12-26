import { useState, type FormEvent } from 'react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import { KayitSonrasiGirisHatasi } from '../context/OturumContext.tsx';
import { ApiHatasi } from '../api/istemci.ts';
import { guvenliHedef } from '../yonlendirme.ts';
import { OKUL_NO_HATASI, OKUL_NO_IPUCU, OKUL_NO_UZUNLUGU, okulNumarasiGecerliMi } from '../okulNumarasi.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { OturumKarti } from '../bilesenler/OturumKarti.tsx';

// Soldaki alandaki kurallar (sunucudaki ödünç kurallarıyla aynı: en çok 3 aktif ödünç, 14 gün)
const KAYIT_MADDELERI = [
  'Aynı anda en fazla 3 kitap ödünç al',
  'Her kitap 14 gün sende kalsın',
  'Rafta olmayan kitap için sıraya gir',
  'Kayıttan sonra bilgilerini tamamla',
];

export function KayitSayfasi() {
  const { kullanici, yukleniyor, kayitOl } = useOturum();
  const navigate = useNavigate();
  // Kitap sayfası → giriş → kayıt yolundan gelindiyse o kitap (yalnız site içi adres).
  const geldigiYer = guvenliHedef((useLocation().state as { geldigiYer?: unknown } | null)?.geldigiYer);
  // Bu formla az önce kayıt olundu mu? (Önceden giriş yapmış biri /kayit'a gelirse kataloğa gider.)
  const [yeniKayit, setYeniKayit] = useState(false);
  const [okulNo, setOkulNo] = useState(''); // sunucuya kullaniciAdi olarak gider
  const [sifre, setSifre] = useState('');
  // Yalnız ön yüzde karşılaştırılır; sunucuya gönderilmez.
  const [sifreTekrar, setSifreTekrar] = useState('');
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);

  if (yukleniyor) {
    return <Yukleniyor />;
  }
  if (kullanici) {
    // Kayıt + otomatik giriş: yeni hesabın profili her zaman boştur, doğrudan Profilim açılır.
    // Kaydedince ya da "Şimdilik geç" deyince geldiği kitaba, yoksa kataloğa döner.
    if (yeniKayit) {
      return <Navigate to="/profil" replace state={{ ilkGiris: true, geldigiYer: geldigiYer ?? undefined }} />;
    }
    return <Navigate to="/" replace />; // önceden giriş yapılmış
  }

  async function submitEt(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (gonderiliyor) return; // çift gönderime karşı
    setHata(null);
    // Numara kurala uymuyorsa ya da şifreler farklıysa sunucuya istek gitmez.
    if (!okulNumarasiGecerliMi(okulNo)) {
      setHata(OKUL_NO_HATASI);
      return;
    }
    // Form noValidate (giriş formu gibi): boş şifre tarayıcı değil burada yakalanır.
    if (sifre === '') {
      setHata('Şifreni yaz.');
      return;
    }
    if (sifre !== sifreTekrar) {
      setHata('Şifreler aynı değil.');
      return;
    }
    setGonderiliyor(true);
    // kayitOl kullanici'yı doldurduğu anda sayfa yeniden çizilir; yeniKayit o çizimde
    // hazır olsun diye istekten ÖNCE ayarlanır, hata olursa geri alınır (GirisSayfasi gibi).
    setYeniKayit(true);
    try {
      await kayitOl(okulNo, sifre); // öğrenci numarası kullanıcı adı alanında gider (API aynı)
      // Başarılı: otomatik giriş yapıldı, yukarıdaki Navigate Profilim'e götürür.
    } catch (e) {
      setYeniKayit(false);
      if (e instanceof KayitSonrasiGirisHatasi) {
        // Kayıt OLDU, yalnız otomatik giriş olmadı: giriş sayfasına bilgiyle git.
        // tur: 'uye' → giriş sayfası seçim ekranını atlayıp öğrenci formunu açar.
        navigate('/giris', {
          replace: true,
          state: {
            bilgi: 'Kaydınız oluşturuldu, lütfen giriş yapın.',
            kullaniciAdi: okulNo,
            tur: 'uye',
            geldigiYer: geldigiYer ?? undefined,
          },
        });
        return;
      }
      if (e instanceof ApiHatasi && typeof e.detail === 'string') {
        // 409 "Bu öğrenci numarası zaten kayıtlı", 422 "Şifre en fazla 72 bayt olabilir"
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
        {/* noValidate: tarayıcının kendi uyarıları yerine submitEt'teki Türkçe mesajlar (giriş formu gibi) */}
        <form className="oturum-form" onSubmit={submitEt} noValidate>
          <label>
            Öğrenci numarası
            {/* type="text" + inputMode: telefonda sayı klavyesi açılır, numara metin olarak kalır. */}
            <input
              type="text"
              inputMode="numeric"
              autoComplete="username"
              maxLength={OKUL_NO_UZUNLUGU}
              required
              aria-describedby="okul-no-ipucu"
              value={okulNo}
              onChange={(e) => setOkulNo(e.target.value)}
            />
            <span id="okul-no-ipucu" className="alan-ipucu">
              {OKUL_NO_IPUCU}
            </span>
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
          <Link to="/giris" state={{ tur: 'uye', geldigiYer: geldigiYer ?? undefined }}>
            Giriş yapın
          </Link>
        </p>
      </OturumKarti>
    </section>
  );
}
