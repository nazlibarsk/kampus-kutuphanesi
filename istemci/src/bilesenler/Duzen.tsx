import { Link, Outlet, useNavigate } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';

// Tüm sayfaların ortak çerçevesi: nav çubuğu ve altında <Outlet />.
// Nav oturuma göre değişir: giriş yoksa "Giriş Yap"/"Kayıt Ol"; varsa
// "Hesabım", kullanıcı adı ve "Çıkış Yap"; kütüphaneciye ayrıca "Kütüphaneci Paneli".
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
      <nav className="duzen-nav">
        <span className="duzen-baslik">Kampüs Kütüphanesi</span>
        <Link to="/">Katalog</Link>
        {kullanici && <Link to="/hesabim">Hesabım</Link>}
        {kullanici?.rol === 'kutuphaneci' && <Link to="/kutuphaneci">Kütüphaneci Paneli</Link>}
        <span className="nav-oturum">
          {kullanici ? (
            <>
              <span>{kullanici.kullaniciAdi}</span>
              <button type="button" onClick={cikisYapVeYonlendir}>
                Çıkış Yap
              </button>
            </>
          ) : (
            <>
              <Link to="/giris">Giriş Yap</Link>
              <Link to="/kayit">Kayıt Ol</Link>
            </>
          )}
        </span>
      </nav>
      <main>
        <Outlet />
      </main>
    </div>
  );
}
