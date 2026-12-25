import { useState, type FormEvent } from 'react';
import { Link, useLocation, useNavigate } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import { gorunenAd, profilEksikMi, useProfil } from '../hooks/useProfil.ts';
import { profilGuncelle, sifreDegistir } from '../api/profil.ts';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';
import type { Profil } from '../tipler.ts';
import { guvenliHedef } from '../yonlendirme.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { OgrenciKarti } from '../bilesenler/OgrenciKarti.tsx';
import { ProfilUyarisi } from '../bilesenler/ProfilUyarisi.tsx';

// Buraya yönlendirenlerin bıraktığı bilgi: giriş sayfası (profil eksik üye, ilkGiris + geldigiYer),
// kayıt sayfası (yeni hesap, ilkGiris + geldigiYer) ya da kitap sayfasındaki "Bilgilerimi tamamla"
// (geldigiYer = o kitap).
interface ProfilSayfasiDurumu {
  ilkGiris?: unknown;
  geldigiYer?: unknown;
}

// '/profil' (yalnız üye; KorumaliRota). Solda form (üç bilgi + değiştirilemeyen öğrenci numarası)
// ve altında şifre değiştirme, sağda öğrenci kartı.
// Girişten, kayıttan ya da kitap sayfasından yönlendirilen üye profili tamamlayınca (ya da
// "Şimdilik geç") geldiği sayfaya, yoksa kataloğa döner. Menüden açılınca kaydedince sayfada kalır.
export function ProfilSayfasi() {
  const { kullanici } = useOturum();
  const { profilDurumu, profilGuncellendi } = useProfil();
  const konum = useLocation();
  const navigate = useNavigate();
  const durum = (konum.state ?? {}) as ProfilSayfasiDurumu;
  const geldigiYer = guvenliHedef(durum.geldigiYer);
  const geriDonulecek = durum.ilkGiris === true || geldigiYer !== null; // menüden açılınca false
  const donusAdresi = geldigiYer ?? '/';
  const [kaydedildi, setKaydedildi] = useState(false);

  function kaydedilince(profil: Profil) {
    profilGuncellendi(profil); // menüdeki nokta ve uyarı hemen kalkar
    if (geriDonulecek && profil.tamam) {
      // Katalog ve kitap sayfası bu bilgiyi gösterir.
      navigate(donusAdresi, { replace: true, state: { bilgi: 'Bilgilerin kaydedildi.' } });
      return;
    }
    setKaydedildi(true);
  }

  return (
    <section className="bolum profil-sayfasi">
      <h2>Profilim</h2>
      {kaydedildi && <p className="bilgi" role="status">Bilgilerin kaydedildi.</p>}
      {profilEksikMi(profilDurumu) && (
        <ProfilUyarisi aciklama="Kitap ödünç alabilmek için aşağıdaki üç bilgiyi doldurman gerekiyor." />
      )}

      {profilDurumu.tur === 'yukleniyor' && <Yukleniyor />}
      {profilDurumu.tur === 'hata' && <HataMesaji mesaj="Bilgilerin yüklenemedi. Lütfen sayfayı yenileyin." />}
      {profilDurumu.tur === 'hazir' && kullanici && (
        <div className="profil-izgara">
          <div className="profil-sol">
            <div className="kart profil-formu-karti">
              <ProfilFormu
                profil={profilDurumu.profil}
                donusAdresi={profilDurumu.profil.tamam ? null : donusAdresi}
                onKaydedildi={kaydedilince}
                onDegisti={() => setKaydedildi(false)}
              />
            </div>
            <div className="kart profil-formu-karti">
              <h3>Şifre değiştir</h3>
              <SifreDegistirFormu />
            </div>
          </div>
          <aside className="profil-kart-alani">
            <h3>Öğrenci kartın</h3>
            <OgrenciKarti
              ad={gorunenAd(profilDurumu, kullanici.kullaniciAdi)}
              uyeNo={kullanici.id}
              okulNo={kullanici.kullaniciAdi}
            />
            <p className="satir-alt">Kartında öğrenci numaran yerine adın soyadın görünür.</p>
          </aside>
        </div>
      )}
    </section>
  );
}

// Form alanları metin olarak tutulur; sunucuya giderken boş (ya da yalnız boşluk) olan null olur.
// Öğrenci numarası burada yok: kayıtta girilir, yalnız gösterilir.
interface ProfilAlanlari {
  adSoyad: string;
  bolum: string;
  ePosta: string;
}

function bosIseNull(deger: string): string | null {
  const temiz = deger.trim();
  return temiz === '' ? null : temiz;
}

interface ProfilFormuProps {
  profil: Profil;
  donusAdresi: string | null; // profil eksikse "Şimdilik geç" bağlantısının hedefi; tamamsa null (bağlantı yok)
  onKaydedildi: (profil: Profil) => void;
  onDegisti: () => void; // yazmaya başlayınca eski "kaydedildi" mesajı kalksın
}

function ProfilFormu({ profil, donusAdresi, onKaydedildi, onDegisti }: ProfilFormuProps) {
  const { token, oturumSuresiDoldu } = useOturum();
  const [alanlar, setAlanlar] = useState<ProfilAlanlari>({
    adSoyad: profil.adSoyad ?? '',
    bolum: profil.bolum ?? '',
    ePosta: profil.ePosta ?? '',
  });
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);

  function alanDegistir(alan: keyof ProfilAlanlari, deger: string) {
    setAlanlar({ ...alanlar, [alan]: deger }); // yeni nesne, state yerinde değişmez
    onDegisti();
  }

  async function gonder(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (gonderiliyor) return; // çift gönderime karşı
    setGonderiliyor(true);
    setHata(null);
    try {
      const guncel = await profilGuncelle(
        {
          adSoyad: bosIseNull(alanlar.adSoyad),
          bolum: bosIseNull(alanlar.bolum),
          ePosta: bosIseNull(alanlar.ePosta),
        },
        token,
      );
      onKaydedildi(guncel);
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        oturumSuresiDoldu();
        return;
      }
      setHata(hataMetni(e)); // ör. 422 (geçersiz e-posta) ya da ağ hatası
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <form className="panel-form profil-formu" onSubmit={gonder}>
      <label>
        Ad soyad
        <input
          autoComplete="name"
          maxLength={100}
          value={alanlar.adSoyad}
          onChange={(e) => alanDegistir('adSoyad', e.target.value)}
        />
      </label>
      <label>
        Öğrenci numarası
        {/* Değiştirilemez: kayıtta girilen öğrenci numarası (readOnly: odaklanır, okunur, yazılmaz) */}
        <input readOnly aria-describedby="ogrenci-no-ipucu" value={profil.ogrenciNo ?? ''} />
        <span id="ogrenci-no-ipucu" className="alan-ipucu">Kayıtta girdiğin numara, değiştirilemez</span>
      </label>
      <label>
        Bölüm
        <input maxLength={100} value={alanlar.bolum} onChange={(e) => alanDegistir('bolum', e.target.value)} />
      </label>
      <label>
        E-posta
        <input
          type="email"
          autoComplete="email"
          maxLength={254}
          aria-describedby="e-posta-ipucu"
          value={alanlar.ePosta}
          onChange={(e) => alanDegistir('ePosta', e.target.value)}
        />
        <span id="e-posta-ipucu" className="alan-ipucu">Kütüphane sana buradan ulaşır</span>
      </label>
      {hata && <p className="hata" role="alert">{hata}</p>}
      <div className="profil-formu-dugmeler">
        <button type="submit" disabled={gonderiliyor}>
          {gonderiliyor ? 'Kaydediliyor…' : 'Kaydet'}
        </button>
        {donusAdresi && (
          <Link to={donusAdresi}>
            {donusAdresi.startsWith('/kitaplar/') ? 'Şimdilik geç, kitaba dön' : 'Şimdilik geç, kataloğa bak'}
          </Link>
        )}
      </div>
    </form>
  );
}

// Şifre değiştirme: mevcut şifre, yeni şifre ve tekrarı. Tekrar yalnız burada karşılaştırılır
// (farklıysa istek gitmez). Sunucu mevcut şifre yanlışsa 400, yeni şifre kurala uymazsa 422 döner.
function SifreDegistirFormu() {
  const { token, oturumSuresiDoldu } = useOturum();
  const [mevcutSifre, setMevcutSifre] = useState('');
  const [yeniSifre, setYeniSifre] = useState('');
  const [yeniSifreTekrar, setYeniSifreTekrar] = useState('');
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);
  const [basari, setBasari] = useState<string | null>(null);

  async function gonder(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (gonderiliyor) return; // çift gönderime karşı
    setHata(null);
    setBasari(null);
    if (yeniSifre !== yeniSifreTekrar) {
      setHata('Yeni şifreler aynı değil.');
      return;
    }
    setGonderiliyor(true);
    try {
      await sifreDegistir(mevcutSifre, yeniSifre, token);
      // Başarılı: alanlar temizlenir (şifre ekranda kalmasın).
      setMevcutSifre('');
      setYeniSifre('');
      setYeniSifreTekrar('');
      setBasari('Şifren değiştirildi.');
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        oturumSuresiDoldu();
        return;
      }
      setHata(hataMetni(e)); // 400 "Mevcut şifre hatalı", 422 "Şifre en fazla 72 bayt olabilir"
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <form className="panel-form" onSubmit={gonder}>
      <label>
        Mevcut şifre
        <input
          type="password"
          autoComplete="current-password"
          required
          value={mevcutSifre}
          onChange={(e) => setMevcutSifre(e.target.value)}
        />
      </label>
      <label>
        Yeni şifre
        <input
          type="password"
          autoComplete="new-password"
          required
          value={yeniSifre}
          onChange={(e) => setYeniSifre(e.target.value)}
        />
      </label>
      <label>
        Yeni şifre (tekrar)
        <input
          type="password"
          autoComplete="new-password"
          required
          value={yeniSifreTekrar}
          onChange={(e) => setYeniSifreTekrar(e.target.value)}
        />
      </label>
      {hata && <p className="hata" role="alert">{hata}</p>}
      {basari && <p className="basari" role="status">{basari}</p>}
      <button type="submit" disabled={gonderiliyor}>
        {gonderiliyor ? 'Değiştiriliyor…' : 'Şifreyi değiştir'}
      </button>
    </form>
  );
}
