import { Link, NavLink, Outlet, useNavigate } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import { SITE_ADI } from '../site.ts';
import { Amblem } from './Amblem.tsx';

// Tüm sayfaların ortak çerçevesi: üst çubuk (<header>: site adı <h1> + <nav>) ve
// altında <main> içinde <Outlet />. Nav oturuma göre değişir: giriş yoksa
// "Giriş Yap"/"Kayıt Ol"; varsa "Hesabım", kullanıcı adı ve "Çıkış Yap";
// kütüphaneciye ayrıca "Kütüphaneci Paneli".
// NavLink (react-router) açık sayfanın bağlantısına aria-current="page" ekler:
// CSS onu işaretler, ekran okuyucu "geçerli sayfa" der.
// Bağlantıyı gizlemek yetki DEĞİLDİR; asıl denetim sunucuda (ödev O2).
export function Duzen() {
  const { kullanici, cikisYap } = useOturum();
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
              <span>{SITE_ADI}</span>
            </Link>
          </h1>
          <nav className="duzen-nav" aria-label="Ana menü">
            {/* end: yalnız tam "/" adresinde işaretli olsun, her sayfada değil */}
            <NavLink to="/" end>
              Katalog
            </NavLink>
            {kullanici && <NavLink to="/hesabim">Hesabım</NavLink>}
            {kullanici?.rol === 'kutuphaneci' && <NavLink to="/kutuphaneci">Kütüphaneci Paneli</NavLink>}
          </nav>
          <div className="nav-oturum">
            {kullanici ? (
              <>
                <span className="nav-kullanici">{kullanici.kullaniciAdi}</span>
                <button type="button" onClick={cikisYapVeYonlendir}>
                  Çıkış Yap
                </button>
              </>
            ) : (
              <>
                <NavLink to="/giris">Giriş Yap</NavLink>
                <NavLink to="/kayit">Kayıt Ol</NavLink>
              </>
            )}
          </div>
        </div>
      </header>
      <main className="icerik">
        <Outlet />
      </main>
    </div>
  );
}
