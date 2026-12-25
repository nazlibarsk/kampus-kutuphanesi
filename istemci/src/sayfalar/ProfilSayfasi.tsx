import { useState, type FormEvent } from 'react';
import { Link, useLocation, useNavigate } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import { profilEksikMi, useProfil } from '../hooks/useProfil.ts';
import { profilGuncelle } from '../api/profil.ts';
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

// '/profil' (yalnız üye; KorumaliRota). Solda dört alanlı form, sağda öğrenci kartı.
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
        <ProfilUyarisi aciklama="Kitap ödünç alabilmek için aşağıdaki dört bilgiyi doldurman gerekiyor." />
      )}

      {profilDurumu.tur === 'yukleniyor' && <Yukleniyor />}
      {profilDurumu.tur === 'hata' && <HataMesaji mesaj="Bilgilerin yüklenemedi. Lütfen sayfayı yenileyin." />}
      {profilDurumu.tur === 'hazir' && kullanici && (
        <div className="profil-izgara">
          <div className="kart profil-formu-karti">
            <ProfilFormu
              profil={profilDurumu.profil}
              donusAdresi={profilDurumu.profil.tamam ? null : donusAdresi}
              onKaydedildi={kaydedilince}
              onDegisti={() => setKaydedildi(false)}
            />
          </div>
          <aside className="profil-kart-alani">
            <h3>Öğrenci kartın</h3>
            <OgrenciKarti ad={profilDurumu.profil.adSoyad ?? kullanici.kullaniciAdi} uyeNo={kullanici.id} />
            <p className="satir-alt">Kartında kullanıcı adın yerine adın soyadın görünür.</p>
          </aside>
        </div>
      )}
    </section>
  );
}

// Form alanları metin olarak tutulur; sunucuya giderken boş (ya da yalnız boşluk) olan null olur.
interface ProfilAlanlari {
  adSoyad: string;
  ogrenciNo: string;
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
    ogrenciNo: profil.ogrenciNo ?? '',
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
          ogrenciNo: bosIseNull(alanlar.ogrenciNo),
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
      setHata(hataMetni(e)); // ör. 409 "Bu öğrenci numarası başka bir üyede kayıtlı"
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
        <input
          inputMode="numeric"
          pattern="[0-9]*"
          maxLength={20}
          aria-describedby="ogrenci-no-ipucu"
          value={alanlar.ogrenciNo}
          onChange={(e) => alanDegistir('ogrenciNo', e.target.value)}
        />
        <span id="ogrenci-no-ipucu" className="alan-ipucu">Yalnız rakam</span>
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
