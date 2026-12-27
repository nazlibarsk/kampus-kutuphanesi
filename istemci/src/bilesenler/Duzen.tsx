import { Link, NavLink, Outlet, useNavigate } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import { gorunenAd, profilEksikMi, useProfil } from '../hooks/useProfil.ts';
import { SiteAdi } from './SiteAdi.tsx';
import { Amblem } from './Amblem.tsx';
import { BildirimAlani } from './BildirimAlani.tsx';

// Tüm sayfaların ortak çerçevesi: üst çubuk (<header>: site adı <h1> + <nav>) ve
// altında <main> içinde <Outlet />. Nav oturuma göre değişir: giriş yoksa
// "Giriş yap"/"Kayıt ol"; öğrenciye "Hesabım", adıyla Profilim düğmesi ve "Çıkış yap";
// kütüphaneciye "Kütüphaneci Paneli", adıyla yeşil Profilim düğmesi ve "Çıkış yap" (Hesabım yok).
// NavLink (react-router) açık sayfanın bağlantısına aria-current="page" ekler:
// CSS onu işaretler, ekran okuyucu "geçerli sayfa" der.
// Bağlantıyı gizlemek yetki DEĞİLDİR; asıl denetim sunucuda (ödev O2).
export function Duzen() {
  const { kullanici, cikisYap } = useOturum();
  const { profilDurumu } = useProfil();
  // "Profil eksik" yalnız öğrencide (sunucu kütüphanecide zaten tamam döndürür).
  const eksik = kullanici?.rol === 'uye' && profilEksikMi(profilDurumu);
  const yedekAd = kullanici?.rol === 'kutuphaneci' ? 'Personel' : (kullanici?.kullaniciAdi ?? '');
  const gorunen = gorunenAd(profilDurumu, yedekAd);
  const navigate = useNavigate();

  // Çıkışta katalog. Yönlendirme state'siz: sonra giriş yapan kişi
  // önceki kişinin sayfasına gönderilmez (App'teki useTransitions={false} notu).
  function cikisYapVeYonlendir() {
    cikisYap();
    navigate('/');
  }

  return (
    <div className="duzen">
      <header className="ust-cubuk">
        <div className="ust-cubuk-ic">
          {/* Site adı + amblem; tıklayınca katalog (NavLink değil: "açık sayfa" işareti almaz) */}
          <h1 className="duzen-baslik">
            <Link to="/" className="marka">
              <Amblem boyut={40} />
              <SiteAdi renkli />
            </Link>
          </h1>
          <nav className="duzen-nav" aria-label="Ana menü">
            {/* end: yalnız tam "/" adresinde işaretli olsun, her sayfada değil */}
            <NavLink to="/" end>
              Katalog
            </NavLink>
            {/* Hesabım yalnız öğrenciye; kütüphanecinin sayfası panel */}
            {kullanici?.rol === 'uye' && <NavLink to="/hesabim">Hesabım</NavLink>}
            {/* Okur Ligi yalnız öğrenciye (sunucu da yalnız üyeye açık) */}
            {kullanici?.rol === 'uye' && <NavLink to="/okur-ligi">Okur Ligi</NavLink>}
            {kullanici?.rol === 'kutuphaneci' && <NavLink to="/kutuphaneci">Kütüphaneci Paneli</NavLink>}
          </nav>
          <div className="nav-oturum">
            {kullanici ? (
              <>
                {/* Ad (öğrencide ad soyad, boşsa öğrenci numarası; kütüphanecide ad soyad, boşsa
                    "Personel") Profilim'e giden yuvarlak düğme: baş harf dairesi. Öğrencinin profili
                    eksikse turuncu nokta (ekran okuyucu için yazısı da var); kütüphanecide nokta yok,
                    düğme yeşil. */}
                <NavLink
                  to="/profil"
                  className={kullanici.rol === 'kutuphaneci' ? 'kullanici-dugmesi personel' : 'kullanici-dugmesi'}
                >
                  <span className="bas-harf" aria-hidden="true">
                    {gorunen.charAt(0).toLocaleUpperCase('tr-TR')}
                    {eksik && <span className="eksik-noktasi" />}
                  </span>
                  <span className="kullanici-dugmesi-ad">{gorunen}</span>
                  {eksik && <span className="ekran-okuyucu">, bilgilerin eksik</span>}
                </NavLink>
                <button type="button" onClick={cikisYapVeYonlendir}>
                  Çıkış yap
                </button>
              </>
            ) : (
              <>
                <NavLink to="/giris">Giriş yap</NavLink>
                <NavLink to="/kayit">Kayıt ol</NavLink>
              </>
            )}
          </div>
        </div>
      </header>
      <main className="icerik">
        <Outlet />
      </main>
      {/* Canlı bildirimler (E1): yalnız öğrencide dolar; ekran okuyucu bölgesi hep durur */}
      <BildirimAlani />
    </div>
  );
}
