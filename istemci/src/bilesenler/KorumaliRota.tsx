import type { ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import type { Rol } from '../tipler.ts';
import { Yukleniyor } from './Yukleniyor.tsx';

interface KorumaliRotaProps {
  children: ReactNode;
  rolGerekli?: Rol;
  // Öğrenci sayfaları (Hesabım, ödünç ekranı): kütüphaneci gelirse mesaj yerine
  // panele yönlendirilir. Sunucudaki yetkiler değişmez; yalnız arayüz kolaylığı.
  kutuphaneciPanele?: boolean;
}

// Yedekten geri yükleme sürerken bekletir (yoksa yenilenen sayfa yanlışlıkla
// /giris'e atardı). Giriş yoksa /giris'e yönlendirir (401'in ekrandaki karşılığı);
// geldiği adres state'te taşınır, girişten sonra oraya dönülür. Rol uymazsa
// yönlendirmez, mesaj gösterir (403'ün karşılığı: kullanıcı zaten giriş yapmış).
// Asıl yetki denetimi sunucudadır; bu yalnız arayüz kolaylığıdır (ödev O2).
export function KorumaliRota({ children, rolGerekli, kutuphaneciPanele = false }: KorumaliRotaProps) {
  const { kullanici, yukleniyor } = useOturum();
  const konum = useLocation();

  if (yukleniyor) {
    return <Yukleniyor />;
  }

  if (kullanici === null) {
    return (
      <Navigate to="/giris" replace state={{ geldigiYer: konum.pathname + konum.search }} />
    );
  }

  if (kutuphaneciPanele && kullanici.rol === 'kutuphaneci') {
    return <Navigate to="/kutuphaneci" replace />;
  }

  if (rolGerekli && kullanici.rol !== rolGerekli) {
    return (
      <p className="sayfa-hata" role="alert">
        {rolGerekli === 'kutuphaneci'
          ? 'Bu sayfayı görüntülemek için kütüphaneci yetkisine sahip olmalısınız.'
          : 'Bu sayfa yalnız öğrenciler içindir.'}
      </p>
    );
  }

  return <>{children}</>;
}
