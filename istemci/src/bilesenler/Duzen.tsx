import { Link, NavLink, Outlet, useNavigate } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import { gorunenAd, profilEksikMi, useProfil } from '../hooks/useProfil.ts';
import { SITE_ADI } from '../site.ts';
import { Amblem } from './Amblem.tsx';

// Tüm sayfaların ortak çerçevesi: üst çubuk (<header>: site adı <h1> + <nav>) ve
// altında <main> içinde <Outlet />. Nav oturuma göre değişir: giriş yoksa
// "Giriş Yap"/"Kayıt Ol"; öğrenciye "Hesabım", adıyla Profilim düğmesi ve "Çıkış Yap";
// kütüphaneciye "Kütüphaneci Paneli", "Personel" etiketi ve "Çıkış Yap" (Hesabım yok).
// NavLink (react-router) açık sayfanın bağlantısına aria-current="page" ekler:
// CSS onu işaretler, ekran okuyucu "geçerli sayfa" der.
// Bağlantıyı gizlemek yetki DEĞİLDİR; asıl denetim sunucuda (ödev O2).
export function Duzen() {
  const { kullanici, cikisYap } = useOturum();
  const { profilDurumu } = useProfil();
  const eksik = profilEksikMi(profilDurumu);
  const uyeAdi = gorunenAd(profilDurumu, kullanici?.kullaniciAdi ?? '');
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
            {/* Hesabım yalnız öğrenciye; kütüphanecinin sayfası panel */}
            {kullanici?.rol === 'uye' && <NavLink to="/hesabim">Hesabım</NavLink>}
            {kullanici?.rol === 'kutuphaneci' && <NavLink to="/kutuphaneci">Kütüphaneci Paneli</NavLink>}
          </nav>
          <div className="nav-oturum">
            {kullanici ? (
              <>
                {/* Üyede ad (ad soyad; boşsa öğrenci numarası) Profilim'e giden yuvarlak düğme:
                    baş harf dairesi, profil eksikse turuncu nokta (ekran okuyucu için yazısı da var).
                    Kütüphanecinin profili yok: e-posta yerine yeşil "Personel" etiketi. */}
                {kullanici.rol === 'uye' ? (
                  <NavLink to="/profil" className="kullanici-dugmesi">
                    <span className="bas-harf" aria-hidden="true">
                      {uyeAdi.charAt(0).toLocaleUpperCase('tr-TR')}
                      {eksik && <span className="eksik-noktasi" />}
                    </span>
                    <span className="kullanici-dugmesi-ad">{uyeAdi}</span>
                    {eksik && <span className="ekran-okuyucu">, bilgilerin eksik</span>}
                  </NavLink>
                ) : (
                  <span className="personel-etiketi">Personel</span>
                )}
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
