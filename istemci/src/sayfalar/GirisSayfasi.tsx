import { useState, type FormEvent } from 'react';
import { Link, Navigate, useLocation } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import { useProfil } from '../hooks/useProfil.ts';
import { guvenliHedef } from '../yonlendirme.ts';
import { OKUL_NO_HATASI, OKUL_NO_IPUCU, OKUL_NO_UZUNLUGU, okulNumarasiGecerliMi } from '../okulNumarasi.ts';
import { EPOSTA_HATASI, epostaGecerliMi } from '../eposta.ts';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';
import type { Rol } from '../tipler.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { OturumKarti, type OturumRengi } from '../bilesenler/OturumKarti.tsx';
import { Amblem } from '../bilesenler/Amblem.tsx';
import { SITE_SLOGANI } from '../site.ts';
import { SiteAdi } from '../bilesenler/SiteAdi.tsx';

// Bu sayfaya yönlendirenlerin bıraktığı bilgi (useLocation().state):
// KorumaliRota / KitapDetay → geldigiYer; KayitSayfasi → bilgi + kullaniciAdi + tur (+ geldigiYer).
interface GirisDurumu {
  geldigiYer?: unknown;
  bilgi?: unknown;
  kullaniciAdi?: unknown;
  tur?: unknown;
}

// Giriş türleri. "Öğrenci" yalnız ekrandaki ad; sunucudaki rol 'uye'.
// sifreUnuttum: "Şifreni mi unuttun?" düğmesine basınca açılan açıklama.
const GIRIS_TURLERI: Record<
  Rol,
  { baslik: string; aciklama: string; renk: OturumRengi; desen: 'halka' | 'daire'; sifreUnuttum: string }
> = {
  uye: {
    baslik: 'Öğrenci Girişi',
    aciklama: 'Ödünçlerini gör, kitap rezerve et.',
    renk: 'lacivert',
    desen: 'halka',
    sifreUnuttum: 'Öğrenci kimliğinle kütüphaneye uğra. Kütüphaneci sana geçici bir şifre versin.',
  },
  kutuphaneci: {
    baslik: 'Personel Girişi',
    aciklama: 'Ödünç ver, iade al, kitapları yönet.',
    renk: 'yesil',
    desen: 'daire',
    sifreUnuttum: 'Personel şifreleri sistem yöneticisi tarafından yenilenir. Yöneticine başvur.',
  },
};

// '/giris': önce giriş türü seçilir, sonra form çıkar. Seçilen tür bileşenin
// state'inde tutulur; adres ve location.state değişmez, geldigiYer kaybolmaz.
export function GirisSayfasi() {
  const konum = useLocation();
  const durum = (konum.state ?? {}) as GirisDurumu;
  const { kullanici, yukleniyor, girisYap, sureDoldu } = useOturum();
  const { profilDurumu } = useProfil();
  // Kayıttan gelen kişi seçim ekranını görmeden öğrenci formuna gelir.
  const [tur, setTur] = useState<Rol | null>(durum.tur === 'uye' ? 'uye' : null);
  const [kullaniciAdi, setKullaniciAdi] = useState(
    typeof durum.kullaniciAdi === 'string' ? durum.kullaniciAdi : '',
  );
  const [sifre, setSifre] = useState('');
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  // "Şifreni mi unuttun?" açıklaması açık mı?
  const [unuttumAcik, setUnuttumAcik] = useState(false);
  // Bu formla az önce giriş yapıldı mı? (Önceden giriş yapmış biri /giris'e gelirse
  // eskisi gibi kataloğa gider; yalnız yeni giriş yapan personel panele gider.)
  const [yeniGiris, setYeniGiris] = useState(false);

  if (yukleniyor) {
    return <Yukleniyor />;
  }
  // Giriş yapılmışsa hedefe git: geldiği sayfa; yoksa personel Kütüphaneci Paneli'ne,
  // öğrenci kataloğa. Yönlendirme yalnız burada yapılır.
  if (kullanici) {
    // Bu formla yeni giriş yapan ÜYENİN profili eksikse önce Profilim (her girişte; sayfa
    // yenileme ve gezinme bu sayfadan geçmez, yönlendirme olmaz). Profil okunurken beklenir;
    // okunamazsa giriş engellenmez, aşağıdaki normal hedefe gidilir. Geldiği sayfa Profilim'e
    // taşınır: kaydedince ya da "Şimdilik geç" deyince oraya döner.
    if (yeniGiris && kullanici.rol === 'uye') {
      if (profilDurumu.tur === 'yukleniyor') {
        return <Yukleniyor />;
      }
      if (profilDurumu.tur === 'hazir' && !profilDurumu.profil.tamam) {
        return (
          <Navigate
            to="/profil"
            replace
            state={{ ilkGiris: true, geldigiYer: guvenliHedef(durum.geldigiYer) ?? undefined }}
          />
        );
      }
    }
    const hedef =
      guvenliHedef(durum.geldigiYer) ??
      (kullanici.rol === 'kutuphaneci' ? '/kutuphaneci' : '/');
    return <Navigate to={hedef} replace />;
  }

  async function submitEt(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (gonderiliyor || tur === null) return; // çift gönderime karşı
    setHata(null);
    // Öğrenci girişi öğrenci numarasıyla: kurala uymuyorsa sunucuya istek gitmez.
    if (tur === 'uye' && !okulNumarasiGecerliMi(kullaniciAdi)) {
      setHata(OKUL_NO_HATASI);
      return;
    }
    // Personel girişi e-postayla: biçim bizim desenimizle denetlenir (form noValidate,
    // tarayıcının kendi uyarısı çıkmaz).
    if (tur === 'kutuphaneci' && !epostaGecerliMi(kullaniciAdi)) {
      setHata(EPOSTA_HATASI);
      return;
    }
    // noValidate required'ı da kapatır: boş şifre de burada yakalanır.
    if (sifre === '') {
      setHata('Şifreni yaz.');
      return;
    }
    setGonderiliyor(true);
    // girisYap kullanici'yı doldurduğu anda sayfa yeniden çizilir; yeniGiris o
    // çizimde hazır olsun diye istekten ÖNCE ayarlanır, hata olursa geri alınır.
    setYeniGiris(true);
    try {
      await girisYap(kullaniciAdi, sifre, tur);
      // Başarılı: kullanici dolar, yukarıdaki Navigate yönlendirir.
    } catch (e) {
      setYeniGiris(false);
      if (e instanceof ApiHatasi && e.status === 401) {
        setHata(tur === 'uye' ? 'Öğrenci numarası ya da şifre hatalı.' : 'E-posta ya da şifre hatalı.');
      } else if (e instanceof ApiHatasi && e.status === 429) {
        // E3 hız sınırı: aynı hesaba dakikada 5'ten fazla deneme. Sunucunun mesajı (noktalı) gösterilir.
        setHata(hataMetni(e));
      } else if (e instanceof ApiHatasi) {
        setHata('Giriş yapılırken bir hata oluştu. Tekrar dene.');
      } else {
        // GirisTuruHatasi ("Bu bir personel hesabı…") ya da ağ hatası ("Sunucuya ulaşılamadı…")
        setHata(e instanceof Error ? e.message : 'Beklenmeyen bir hata oluştu.');
      }
      setGonderiliyor(false);
    }
  }

  // Tür değişince kutular boşalır: öğrenci numarası personel e-posta kutusunda kalmasın.
  function turuDegistir() {
    setTur(null);
    setKullaniciAdi('');
    setSifre('');
    setHata(null);
    setUnuttumAcik(false);
  }

  // Kayıt bağlantıları geldiği sayfayı (ör. bir kitap) taşır: kayıttan sonra Profilim oraya döner.
  const kayitDurumu = { geldigiYer: guvenliHedef(durum.geldigiYer) ?? undefined };

  // Her iki ekranın üstünde: süre doldu ve kayıt bilgisi mesajları
  const mesajlar = (
    <>
      {sureDoldu && <p className="sayfa-hata" role="alert">Oturumunun süresi doldu, tekrar giriş yap.</p>}
      {typeof durum.bilgi === 'string' && <p className="bilgi" role="status">{durum.bilgi}</p>}
    </>
  );

  if (tur === null) {
    return (
      <section className="bolum giris-secim">
        <Amblem boyut={80} />
        <h2>
          <SiteAdi renkli ek="'e" /> hoş geldin
        </h2>
        <p className="giris-secim-alt">{SITE_SLOGANI} Devam etmek için giriş türünüzü seçin.</p>
        {mesajlar}
        <div className="giris-turleri">
          {(['uye', 'kutuphaneci'] as const).map((rol) => (
            <button
              key={rol}
              type="button"
              className={`giris-turu oturum-${GIRIS_TURLERI[rol].renk}`}
              onClick={() => setTur(rol)}
            >
              {rol === 'uye' ? <KepSimgesi /> : <KitaplarSimgesi />}
              <span className="giris-turu-baslik">{GIRIS_TURLERI[rol].baslik}</span>
              <span className="giris-turu-aciklama">{GIRIS_TURLERI[rol].aciklama}</span>
            </button>
          ))}
        </div>
        <p className="giris-secim-alt">
          Hesabın yok mu?{' '}
          <Link to="/kayit" state={kayitDurumu}>
            Öğrenci kaydı oluşturun
          </Link>
        </p>
      </section>
    );
  }

  const secilen = GIRIS_TURLERI[tur];
  return (
    <section className="bolum oturum-sayfasi">
      {mesajlar}
      <OturumKarti renk={secilen.renk} desen={secilen.desen} baslik={secilen.baslik} aciklama={secilen.aciklama}>
        <button type="button" className="tur-degistir" onClick={turuDegistir}>
          ‹ Giriş türünü değiştir
        </button>
        {/* noValidate: tarayıcının kendi (dili bize bağlı olmayan) uyarıları yerine
            submitEt'teki Türkçe mesajlar görünür. type ve required yine durur
            (klavye türü, ekran okuyucu "zorunlu" bilgisi). */}
        <form className="oturum-form" onSubmit={submitEt} noValidate>
          {/* Öğrenci: öğrenci numarası (type="text" + inputMode: telefonda sayı klavyesi açılır,
              metin olarak kalır). Personel: e-posta (type="email"). Sunucuya ikisi de username. */}
          <label>
            {tur === 'uye' ? 'Öğrenci numarası' : 'Personel e-posta'}
            <input
              type={tur === 'uye' ? 'text' : 'email'}
              inputMode={tur === 'uye' ? 'numeric' : undefined}
              maxLength={tur === 'uye' ? OKUL_NO_UZUNLUGU : undefined}
              placeholder={tur === 'uye' ? OKUL_NO_IPUCU : 'ad@example.com'}
              autoComplete="username"
              required
              autoFocus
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
            {gonderiliyor ? 'Giriş yapılıyor…' : 'Giriş yap'}
          </button>
        </form>
        {/* Bağlantı görünümlü düğme (sayfa değişmez): açıklama hemen altında açılır/kapanır */}
        <button
          type="button"
          className="baglanti-dugme"
          aria-expanded={unuttumAcik}
          aria-controls="sifre-unuttum"
          onClick={() => setUnuttumAcik(!unuttumAcik)}
        >
          Şifreni mi unuttun?
        </button>
        {unuttumAcik && (
          <p id="sifre-unuttum" className="sifre-unuttum">
            {secilen.sifreUnuttum}
          </p>
        )}
        {tur === 'uye' ? (
          <p className="oturum-alt">
            Hesabın yok mu?{' '}
            <Link to="/kayit" state={kayitDurumu}>
              Kayıt olun
            </Link>
          </p>
        ) : (
          <p className="oturum-alt">Personel hesapları kütüphane tarafından açılır.</p>
        )}
      </OturumKarti>
    </section>
  );
}

// Satır içi SVG simgeler (resim dosyası yok). aria-hidden: düğmenin adı yazıdan gelir.
function KepSimgesi() {
  return (
    <svg className="giris-turu-simge" viewBox="0 0 48 48" aria-hidden="true">
      <path d="M4 18 24 9l20 9-20 9z" />
      <path d="M12 22v9c0 3 5 6 12 6s12-3 12-6v-9" />
      <path d="M44 18v10" />
    </svg>
  );
}

function KitaplarSimgesi() {
  return (
    <svg className="giris-turu-simge" viewBox="0 0 48 48" aria-hidden="true">
      <rect x="6" y="8" width="9" height="32" rx="1.5" />
      <rect x="15" y="8" width="9" height="32" rx="1.5" />
      <path d="M27 11.5l8.5-2.3 7.8 29.3-8.5 2.3z" />
      <path d="M6 15h18" />
    </svg>
  );
}
