import { Link, Outlet } from 'react-router';

// Tüm sayfaların ortak çerçevesi: üstte nav çubuğu, altında <Outlet />
// (o anda eşleşen alt rotanın sayfası buraya yerleşir).
// Giriş/çıkış bağlantıları ve role göre "Hesabım"/"Kütüphaneci Paneli"
// Adım 10'da useOturum() ile eklenecek.
export function Duzen() {
  return (
    <div className="duzen">
      <nav className="duzen-nav">
        <span className="duzen-baslik">Kampüs Kütüphanesi</span>
        <Link to="/">Katalog</Link>
      </nav>
      <main>
        <Outlet />
      </main>
    </div>
  );
}
