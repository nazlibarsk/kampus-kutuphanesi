import { useState, type FormEvent } from 'react';
import { Link, Navigate, useLocation } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import { useProfil } from '../hooks/useProfil.ts';
import { guvenliHedef } from '../yonlendirme.ts';
import { OKUL_NO_HATASI, OKUL_NO_UZUNLUGU, okulNumarasiGecerliMi } from '../okulNumarasi.ts';
import { ApiHatasi } from '../api/istemci.ts';
import type { Rol } from '../tipler.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { OturumKarti, type OturumRengi } from '../bilesenler/OturumKarti.tsx';
import { Amblem } from '../bilesenler/Amblem.tsx';
import { SITE_ADI, SITE_SLOGANI } from '../site.ts';

// Bu sayfaya yönlendirenlerin bıraktığı bilgi (useLocation().state):
// KorumaliRota / KitapDetay → geldigiYer; KayitSayfasi → bilgi + kullaniciAdi + tur (+ geldigiYer).
interface GirisDurumu {
  geldigiYer?: unknown;
  bilgi?: unknown;
  kullaniciAdi?: unknown;
  tur?: unknown;
}

// Giriş türleri. "Öğrenci" yalnız ekrandaki ad; sunucudaki rol 'uye'.
const GIRIS_TURLERI: Record<Rol, { baslik: string; aciklama: string; renk: OturumRengi; desen: 'halka' | 'daire' }> = {
  uye: {
    baslik: 'Öğrenci Girişi',
    aciklama: 'Ödünçlerini gör, kitap rezerve et.',
    renk: 'lacivert',
    desen: 'halka',
  },
  kutuphaneci: {
    baslik: 'Personel Girişi',
    aciklama: 'Ödünç ver, iade al, kitapları yönet.',
    renk: 'yesil',
    desen: 'daire',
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
  // Bu formla az önce giriş yapıldı mı? (Önceden giriş yapmış biri /giris'e gelirse
  // eskisi gibi kataloğa gider; yalnız yeni giriş yapan personel panele gider.)
  const [yeniGiris, setYeniGiris] = useState(false);

  if (yukleniyor) {
    return <Yukleniyor />;
  }
  // Giriş yapılmışsa hedefe git: geldiği sayfa; yoksa yeni giriş yapan personel
  // Kütüphaneci Paneli'ne, diğerleri kataloğa. Yönlendirme yalnız burada yapılır.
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
      (yeniGiris && kullanici.rol === 'kutuphaneci' ? '/kutuphaneci' : '/');
    return <Navigate to={hedef} replace />;
  }

  async function submitEt(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (gonderiliyor || tur === null) return; // çift gönderime karşı
    setHata(null);
    // Öğrenci girişi okul numarasıyla: kurala uymuyorsa sunucuya istek gitmez.
    if (tur === 'uye' && !okulNumarasiGecerliMi(kullaniciAdi)) {
      setHata(OKUL_NO_HATASI);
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
        setHata(tur === 'uye' ? 'Okul numarası ya da şifre hatalı.' : 'Kullanıcı adı ya da şifre hatalı.');
      } else if (e instanceof ApiHatasi) {
        setHata('Giriş yapılırken bir hata oluştu. Lütfen tekrar deneyin.');
      } else {
        // GirisTuruHatasi ("Bu bir personel hesabı…") ya da ağ hatası ("Sunucuya ulaşılamadı…")
        setHata(e instanceof Error ? e.message : 'Beklenmeyen bir hata oluştu.');
      }
      setGonderiliyor(false);
    }
  }

  function turuDegistir() {
    setTur(null);
    setSifre('');
    setHata(null);
  }

  // Kayıt bağlantıları geldiği sayfayı (ör. bir kitap) taşır: kayıttan sonra Profilim oraya döner.
  const kayitDurumu = { geldigiYer: guvenliHedef(durum.geldigiYer) ?? undefined };

  // Her iki ekranın üstünde: süre doldu ve kayıt bilgisi mesajları
  const mesajlar = (
    <>
      {sureDoldu && <p className="sayfa-hata" role="alert">Oturumunuzun süresi doldu, lütfen tekrar giriş yapın.</p>}
      {typeof durum.bilgi === 'string' && <p className="bilgi" role="status">{durum.bilgi}</p>}
    </>
  );

  if (tur === null) {
    return (
      <section className="bolum giris-secim">
        <Amblem boyut={80} />
        <h2>{SITE_ADI}'e hoş geldiniz</h2>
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
          Hesabınız yok mu?{' '}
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
        <form className="oturum-form" onSubmit={submitEt}>
          {/* Öğrenci: okul numarası (type="text" + inputMode: telefonda sayı klavyesi açılır,
              metin olarak kalır). Personel: kullanıcı adı. Sunucuya ikisi de username. */}
          <label>
            {tur === 'uye' ? 'Okul numarası' : 'Kullanıcı adı'}
            <input
              type="text"
              inputMode={tur === 'uye' ? 'numeric' : undefined}
              maxLength={tur === 'uye' ? OKUL_NO_UZUNLUGU : undefined}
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
            {gonderiliyor ? 'Giriş yapılıyor…' : 'Giriş Yap'}
          </button>
        </form>
        {tur === 'uye' ? (
          <p className="oturum-alt">
            Hesabınız yok mu?{' '}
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
