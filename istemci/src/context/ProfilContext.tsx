import { createContext, useEffect, useState, type ReactNode } from 'react';
import type { Profil } from '../tipler.ts';
import { profilGetir } from '../api/profil.ts';
import { ApiHatasi } from '../api/istemci.ts';
import { useOturum } from '../hooks/useOturum.ts';

// Profil birkaç yerde gerekir (menüdeki ad ve turuncu nokta, Hesabım uyarısı, öğrenci/personel
// kartındaki ad, Profilim, girişten sonraki yönlendirme); her biri ayrı istek atmasın diye
// tek yerde tutulur. Ziyaretçi için istek atılmaz ('yok'). Kütüphanecinin profili de çekilir
// (menüdeki ad); sunucu kütüphanecide `tamam`ı hep true döndürür, "eksik" uyarısı çıkmaz.
export type ProfilDurumu =
  | { tur: 'yok' }
  | { tur: 'yukleniyor' }
  | { tur: 'hata' }
  | { tur: 'hazir'; profil: Profil };

export interface ProfilBaglami {
  profilDurumu: ProfilDurumu;
  // Profilim kaydedince sunucunun döndürdüğü profil buraya yazılır: nokta ve uyarı hemen kalkar.
  profilGuncellendi: (profil: Profil) => void;
}

export const ProfilContext = createContext<ProfilBaglami | null>(null);

// Hangi token için çekildiği de saklanır: giriş/çıkış ya da hesap değişince eski kişinin
// profili bir an bile "hazır" görünmez (yeni token için cevap gelene kadar 'yukleniyor').
interface ProfilKaydi {
  token: string;
  durum: { tur: 'hata' } | { tur: 'hazir'; profil: Profil };
}

interface ProfilProviderProps {
  children: ReactNode;
}

export function ProfilProvider({ children }: ProfilProviderProps) {
  const { kullanici, token, oturumSuresiDoldu } = useOturum();
  const [kayit, setKayit] = useState<ProfilKaydi | null>(null);
  const girisVar = kullanici !== null;

  useEffect(() => {
    if (!girisVar || token === null) return;
    const controller = new AbortController();
    const istekToken = token;
    async function getir() {
      try {
        const profil = await profilGetir(istekToken, controller.signal);
        setKayit({ token: istekToken, durum: { tur: 'hazir', profil } });
      } catch (e) {
        if (e instanceof DOMException && e.name === 'AbortError') return;
        if (e instanceof ApiHatasi && e.status === 401) {
          oturumSuresiDoldu(); // ders §10.4.4
          return;
        }
        // Profil okunamadı: hiçbir şey engellenmez (nokta ve uyarı gösterilmez).
        setKayit({ token: istekToken, durum: { tur: 'hata' } });
      }
    }
    getir();
    return () => controller.abort();
    // Yalnız oturum değişince yeniden çekilir (oturumSuresiDoldu her render'da yeni fonksiyondur).
  }, [token, girisVar]);

  let profilDurumu: ProfilDurumu;
  if (!girisVar || token === null) {
    profilDurumu = { tur: 'yok' };
  } else if (kayit === null || kayit.token !== token) {
    profilDurumu = { tur: 'yukleniyor' };
  } else {
    profilDurumu = kayit.durum;
  }

  function profilGuncellendi(profil: Profil) {
    if (token !== null) setKayit({ token, durum: { tur: 'hazir', profil } });
  }

  return (
    <ProfilContext.Provider value={{ profilDurumu, profilGuncellendi }}>{children}</ProfilContext.Provider>
  );
}
