import { useContext } from 'react';
import { ProfilContext } from '../context/ProfilContext.tsx';

// useOturum gibi: ProfilProvider DIŞINDA çağrılırsa açık bir hata fırlatır.
export function useProfil() {
  const baglam = useContext(ProfilContext);
  if (!baglam) {
    throw new Error('useProfil() yalnızca ProfilProvider içinde kullanılabilir.');
  }
  return baglam;
}

// Menüdeki nokta ve uyarılar için: profil okundu ve eksik mi? (Yüklenirken ya da
// okunamadıysa false: belirsiz durumda uyarı gösterilmez.)
export function profilEksikMi(durum: ReturnType<typeof useProfil>['profilDurumu']): boolean {
  return durum.tur === 'hazir' && !durum.profil.tamam;
}

// Menü düğmesi, "Merhaba" yazısı ve öğrenci kartında görünen ad: profildeki ad soyad;
// boşsa (ya da profil henüz okunmadıysa) yedek = kullanıcı adı, öğrencide öğrenci numarası.
export function gorunenAd(durum: ReturnType<typeof useProfil>['profilDurumu'], yedek: string): string {
  return (durum.tur === 'hazir' && durum.profil.adSoyad) || yedek;
}
