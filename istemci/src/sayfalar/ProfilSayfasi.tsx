import { useState, type FormEvent } from 'react';
import { Link, useLocation, useNavigate } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import { gorunenAd, profilEksikMi, useProfil } from '../hooks/useProfil.ts';
import { useVeri } from '../hooks/useVeri.ts';
import { profilGuncelle, sifreDegistir } from '../api/profil.ts';
import { seceneklerGetir } from '../api/secenekler.ts';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';
import { EPOSTA_HATASI, epostaGecerliMi } from '../eposta.ts';
import type { Profil, ProfilSecenekleri } from '../tipler.ts';
import { guvenliHedef } from '../yonlendirme.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { OgrenciKarti } from '../bilesenler/OgrenciKarti.tsx';
import { PersonelKarti } from '../bilesenler/PersonelKarti.tsx';
import { ProfilUyarisi } from '../bilesenler/ProfilUyarisi.tsx';

// Buraya yönlendirenlerin bıraktığı bilgi: giriş sayfası (profil eksik üye, ilkGiris + geldigiYer),
// kayıt sayfası (yeni hesap, ilkGiris + geldigiYer) ya da kitap sayfasındaki "Bilgilerimi tamamla"
// (geldigiYer = o kitap).
interface ProfilSayfasiDurumu {
  ilkGiris?: unknown;
  geldigiYer?: unknown;
}

// '/profil' (giriş gerekli; KorumaliRota). Öğrenciye ve kütüphaneciye ayrı ekran:
// hook'lar koşullu çağrılamadığı için iki ayrı bileşen (öğrencideki seçenek listesi personelde çekilmez).
export function ProfilSayfasi() {
  const { kullanici } = useOturum();
  if (kullanici?.rol === 'kutuphaneci') return <PersonelProfilSayfasi />;
  return <OgrenciProfilSayfasi />;
}

// Öğrenci: solda "Bilgilerin" kartı (ad soyad, değiştirilemeyen öğrenci numarası, fakülte/bölüm/sınıf
// seçimleri, e-posta) ve altında "Şifreni değiştir" kartı, sağda öğrenci kartı.
// Girişten, kayıttan ya da kitap sayfasından yönlendirilen üye profili tamamlayınca (ya da
// "Şimdilik geç") geldiği sayfaya, yoksa kataloğa döner. Menüden açılınca kaydedince sayfada kalır.
function OgrenciProfilSayfasi() {
  const { kullanici } = useOturum();
  const { profilDurumu, profilGuncellendi } = useProfil();
  const konum = useLocation();
  const navigate = useNavigate();
  const durum = (konum.state ?? {}) as ProfilSayfasiDurumu;
  const geldigiYer = guvenliHedef(durum.geldigiYer);
  const geriDonulecek = durum.ilkGiris === true || geldigiYer !== null; // menüden açılınca false
  const donusAdresi = geldigiYer ?? '/';
  const [kaydedildi, setKaydedildi] = useState(false);
  // Fakülte, bölüm ve sınıf listeleri sunucudan (girişsiz uç nokta); bir kez çekilir.
  const secenekler = useVeri<ProfilSecenekleri>((signal) => seceneklerGetir(signal), []);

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
        <ProfilUyarisi aciklama="Kitap ödünç alabilmek için aşağıdaki bilgileri doldurman gerekiyor." />
      )}

      {profilDurumu.tur === 'yukleniyor' && <Yukleniyor />}
      {profilDurumu.tur === 'hata' && <HataMesaji mesaj="Bilgilerin yüklenemedi. Lütfen sayfayı yenileyin." />}
      {profilDurumu.tur === 'hazir' && kullanici && (
        <div className="profil-izgara">
          <div className="profil-sol">
            <div className="kart profil-formu-karti">
              <h3>Bilgilerin</h3>
              {secenekler.tur === 'yukleniyor' && <Yukleniyor />}
              {secenekler.tur === 'hata' && (
                <HataMesaji mesaj="Fakülte ve bölüm listesi yüklenemedi. Lütfen sayfayı yenileyin." />
              )}
              {secenekler.tur === 'basarili' && (
                <ProfilFormu
                  profil={profilDurumu.profil}
                  secenekler={secenekler.veri}
                  donusAdresi={profilDurumu.profil.tamam ? null : donusAdresi}
                  onKaydedildi={kaydedilince}
                  onDegisti={() => setKaydedildi(false)}
                />
              )}
            </div>
            <div className="kart profil-formu-karti">
              <h3>Şifreni değiştir</h3>
              <SifreDegistirFormu />
            </div>
          </div>
          <aside className="profil-kart-alani">
            <h3>Öğrenci kartın</h3>
            {/* Kart kayıtlı profili gösterir (kaydedilmemiş form değil) */}
            <OgrenciKarti
              ad={gorunenAd(profilDurumu, kullanici.kullaniciAdi)}
              uyeNo={kullanici.id}
              okulNo={kullanici.kullaniciAdi}
              bolum={profilDurumu.profil.bolum}
              ayinOkuru={profilDurumu.profil.ayinOkuru}
            />
          </aside>
        </div>
      )}
    </section>
  );
}

// Kütüphaneci: "Bilgilerin" (ad soyad; personel e-postası kilitli) ve "Şifreni değiştir", sağda
// personel kartı. "Profil eksik" kavramı yok: uyarı, yönlendirme ve "Şimdilik geç" yok.
// Düğmeler yeşil (`.personel-profili`, panelle aynı renk).
function PersonelProfilSayfasi() {
  const { kullanici } = useOturum();
  const { profilDurumu, profilGuncellendi } = useProfil();
  const [kaydedildi, setKaydedildi] = useState(false);

  function kaydedilince(profil: Profil) {
    profilGuncellendi(profil); // menüdeki ad hemen değişir
    setKaydedildi(true);
  }

  return (
    <section className="bolum profil-sayfasi personel-profili">
      <h2>Profilim</h2>
      {kaydedildi && <p className="bilgi" role="status">Bilgilerin kaydedildi.</p>}
      {profilDurumu.tur === 'yukleniyor' && <Yukleniyor />}
      {profilDurumu.tur === 'hata' && <HataMesaji mesaj="Bilgilerin yüklenemedi. Lütfen sayfayı yenileyin." />}
      {profilDurumu.tur === 'hazir' && kullanici && (
        <div className="profil-izgara">
          <div className="profil-sol">
            <div className="kart profil-formu-karti">
              <h3>Bilgilerin</h3>
              <PersonelBilgiFormu
                profil={profilDurumu.profil}
                ePosta={kullanici.kullaniciAdi}
                onKaydedildi={kaydedilince}
                onDegisti={() => setKaydedildi(false)}
              />
            </div>
            <div className="kart profil-formu-karti">
              <h3>Şifreni değiştir</h3>
              <SifreDegistirFormu />
            </div>
          </div>
          <aside className="profil-kart-alani">
            <h3>Personel kartın</h3>
            <PersonelKarti ad={gorunenAd(profilDurumu, 'Personel')} ePosta={kullanici.kullaniciAdi} />
          </aside>
        </div>
      )}
    </section>
  );
}

interface PersonelBilgiFormuProps {
  profil: Profil;
  ePosta: string; // giriş adresi (kullanıcı adı); değiştirilemez
  onKaydedildi: (profil: Profil) => void;
  onDegisti: () => void;
}

// Yalnız ad soyad yazılır; diğer alanlar null gider (sunucu kütüphanecide zaten yok sayar).
function PersonelBilgiFormu({ profil, ePosta, onKaydedildi, onDegisti }: PersonelBilgiFormuProps) {
  const { token, oturumSuresiDoldu } = useOturum();
  const [adSoyad, setAdSoyad] = useState(profil.adSoyad ?? '');
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);

  async function gonder(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (gonderiliyor) return; // çift gönderime karşı
    setGonderiliyor(true);
    setHata(null);
    try {
      const guncel = await profilGuncelle(
        { adSoyad: bosIseNull(adSoyad), fakulte: null, bolum: null, sinif: null, ePosta: null },
        token,
      );
      onKaydedildi(guncel);
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        oturumSuresiDoldu();
        return;
      }
      setHata(hataMetni(e)); // ör. 422 (ad 100 karakterden uzun) ya da ağ hatası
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
          value={adSoyad}
          onChange={(e) => {
            setAdSoyad(e.target.value);
            onDegisti();
          }}
        />
      </label>
      <label>
        Personel e-posta
        {/* Değiştirilemez: giriş adresi (readOnly: odaklanır, okunur, yazılmaz) */}
        <input readOnly aria-describedby="personel-e-posta-ipucu" value={ePosta} />
        <span id="personel-e-posta-ipucu" className="alan-ipucu">Giriş adresin, değiştirilemez</span>
      </label>
      {hata && <p className="hata" role="alert">{hata}</p>}
      <div className="profil-formu-dugmeler">
        <button type="submit" disabled={gonderiliyor}>
          {gonderiliyor ? 'Kaydediliyor…' : 'Kaydet'}
        </button>
      </div>
    </form>
  );
}

// Form alanları metin olarak tutulur; sunucuya giderken boş (ya da yalnız boşluk) olan null olur.
// Seçim kutularında boş seçenek ('') "Fakülte seç" gibi seçilmemiş demektir.
// Öğrenci numarası burada yok: kayıtta girilir, yalnız gösterilir.
interface ProfilAlanlari {
  adSoyad: string;
  fakulte: string;
  bolum: string;
  sinif: string;
  ePosta: string;
}

function bosIseNull(deger: string): string | null {
  const temiz = deger.trim();
  return temiz === '' ? null : temiz;
}

// Kayıtlı değer listede yoksa (liste sonradan değiştiyse) seçeneklere eklenir; yoksa seçim kutusu
// başka bir şey gösterirdi. Kaydedilirse sunucu 422 döner, üye listeden yeni bir değer seçer.
function listeyeEkle(liste: string[], deger: string): string[] {
  return deger !== '' && !liste.includes(deger) ? [...liste, deger] : liste;
}

interface ProfilFormuProps {
  profil: Profil;
  secenekler: ProfilSecenekleri;
  donusAdresi: string | null; // profil eksikse "Şimdilik geç" bağlantısının hedefi; tamamsa null (bağlantı yok)
  onKaydedildi: (profil: Profil) => void;
  onDegisti: () => void; // yazmaya başlayınca eski "kaydedildi" mesajı kalksın
}

function ProfilFormu({ profil, secenekler, donusAdresi, onKaydedildi, onDegisti }: ProfilFormuProps) {
  const { token, oturumSuresiDoldu } = useOturum();
  const [alanlar, setAlanlar] = useState<ProfilAlanlari>({
    adSoyad: profil.adSoyad ?? '',
    fakulte: profil.fakulte ?? '',
    bolum: profil.bolum ?? '',
    sinif: profil.sinif ?? '',
    ePosta: profil.ePosta ?? '',
  });
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);

  // Seçilen fakültenin bölümleri; fakülte seçilmediyse boş (bölüm kutusu kapalı).
  const fakulteAdlari = listeyeEkle(
    secenekler.fakulteler.map((f) => f.ad),
    alanlar.fakulte,
  );
  const secilenFakulte = secenekler.fakulteler.find((f) => f.ad === alanlar.fakulte);
  const bolumler = alanlar.fakulte === '' ? [] : listeyeEkle(secilenFakulte?.bolumler ?? [], alanlar.bolum);
  const siniflar = listeyeEkle(secenekler.siniflar, alanlar.sinif);

  function alanDegistir(alan: keyof ProfilAlanlari, deger: string) {
    setAlanlar({ ...alanlar, [alan]: deger }); // yeni nesne, state yerinde değişmez
    onDegisti();
  }

  // Fakülte değişince eski bölüm o fakülteye ait olmayabilir: bölüm "Bölüm seç"e döner.
  function fakulteDegistir(fakulte: string) {
    setAlanlar({ ...alanlar, fakulte, bolum: '' });
    onDegisti();
  }

  async function gonder(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (gonderiliyor) return; // çift gönderime karşı
    setHata(null);
    // Form noValidate: e-posta biçimi tarayıcı değil burada denetlenir (boşsa geçer, yarım kayıt olur).
    const ePosta = bosIseNull(alanlar.ePosta);
    if (ePosta !== null && !epostaGecerliMi(ePosta)) {
      setHata(EPOSTA_HATASI);
      return;
    }
    setGonderiliyor(true);
    try {
      const guncel = await profilGuncelle(
        {
          adSoyad: bosIseNull(alanlar.adSoyad),
          fakulte: bosIseNull(alanlar.fakulte),
          bolum: bosIseNull(alanlar.bolum),
          sinif: bosIseNull(alanlar.sinif),
          ePosta,
        },
        token,
      );
      onKaydedildi(guncel);
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        oturumSuresiDoldu();
        return;
      }
      // ör. 409 (tamamlanmış bilgiler boşaltılamaz), 422 (listede olmayan seçenek) ya da ağ hatası
      setHata(hataMetni(e));
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <form className="panel-form profil-formu" onSubmit={gonder} noValidate>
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
        <span id="ogrenci-no-ipucu" className="alan-ipucu">Kayıtta girdin, değiştirilemez</span>
      </label>
      <label>
        Fakülte
        <select value={alanlar.fakulte} onChange={(e) => fakulteDegistir(e.target.value)}>
          <option value="">Fakülte seç</option>
          {fakulteAdlari.map((ad) => (
            <option key={ad} value={ad}>
              {ad}
            </option>
          ))}
        </select>
      </label>
      <label>
        Bölüm
        {/* Fakülte seçilmeden kapalı: bölüm listesi fakülteye bağlı */}
        <select
          value={alanlar.bolum}
          disabled={alanlar.fakulte === ''}
          aria-describedby="bolum-ipucu"
          onChange={(e) => alanDegistir('bolum', e.target.value)}
        >
          <option value="">Bölüm seç</option>
          {bolumler.map((ad) => (
            <option key={ad} value={ad}>
              {ad}
            </option>
          ))}
        </select>
        <span id="bolum-ipucu" className="alan-ipucu">
          {alanlar.fakulte === '' ? 'Önce fakülteni seç' : 'Seçtiğin fakültenin bölümleri'}
        </span>
      </label>
      <label>
        Sınıf
        <select value={alanlar.sinif} onChange={(e) => alanDegistir('sinif', e.target.value)}>
          <option value="">Sınıf seç</option>
          {siniflar.map((ad) => (
            <option key={ad} value={ad}>
              {ad}
            </option>
          ))}
        </select>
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
    // Form noValidate: boş kutular tarayıcı değil burada yakalanır.
    if (mevcutSifre === '' || yeniSifre === '') {
      setHata(mevcutSifre === '' ? 'Mevcut şifreni yaz.' : 'Yeni şifreni yaz.');
      return;
    }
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
    <form className="panel-form sifre-formu" onSubmit={gonder} noValidate>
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
      <button type="submit" className="ikincil-dugme" disabled={gonderiliyor}>
        {gonderiliyor ? 'Değiştiriliyor…' : 'Şifreyi değiştir'}
      </button>
    </form>
  );
}
