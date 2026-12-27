import { createContext, useState, type ReactNode } from 'react';
import { useOturum } from '../hooks/useOturum.ts';
import { useBildirimSoketi } from '../hooks/useBildirimSoketi.ts';
import type { BildirimMesaji } from '../tipler.ts';

// E1 canlı bildirim: giriş yapan ÖĞRENCİ sunucuya WebSocket'le bağlanır; rezervasyonu hazır olunca
// (nüsha ona ayrıldı) bildirim gelir. Bağlantı uygulama boyunca tek; çıkışta kapanır.
export interface Bildirim {
  rezervasyonId: number;
  kitapBaslik: string;
}

export interface BildirimBaglami {
  bildirimler: Bildirim[]; // ekranda duran bildirimler (kapatılana kadar)
  duyuru: string; // ekran okuyucuya okunacak son bildirim cümlesi
  kapat: (rezervasyonId: number) => void;
  // Her hazır bildiriminde artar: Hesabım bunu useVeri bağımlılığına koyar, liste kendiliğinden yenilenir.
  hazirSayaci: number;
}

export const BildirimContext = createContext<BildirimBaglami | null>(null);

// Bildirimler hangi oturuma ait olduğuyla saklanır: çıkış yapılınca ya da hesap değişince eski
// kişinin bildirimi görünmez (ProfilContext'teki gibi).
interface BildirimKaydi {
  token: string;
  liste: Bildirim[];
  duyuru: string;
}

export function bildirimCumlesi(kitapBaslik: string): string {
  return `${kitapBaslik} senin için ayrıldı`;
}

interface BildirimProviderProps {
  children: ReactNode;
}

export function BildirimProvider({ children }: BildirimProviderProps) {
  const { kullanici, token, oturumSuresiDoldu } = useOturum();
  const [kayit, setKayit] = useState<BildirimKaydi | null>(null);
  const [hazirSayaci, setHazirSayaci] = useState(0);
  // Yalnız öğrenci bağlanır (rezervasyon yalnız öğrencinin; sunucu da kütüphaneciyi 4403 ile kapatır).
  const baglanacakToken = kullanici?.rol === 'uye' ? token : null;

  function mesajGeldi(mesaj: BildirimMesaji) {
    if (mesaj.tip !== 'rezervasyon_hazir' || baglanacakToken === null) return;
    const yeni = { rezervasyonId: mesaj.rezervasyonId, kitapBaslik: mesaj.kitapBaslik };
    setKayit((onceki) => {
      const liste = onceki?.token === baglanacakToken ? onceki.liste : [];
      return {
        token: baglanacakToken,
        // Aynı rezervasyon ikinci kez gelirse (ör. nüsha değişti) tek kart kalır, en üstte.
        liste: [yeni, ...liste.filter((b) => b.rezervasyonId !== yeni.rezervasyonId)],
        duyuru: bildirimCumlesi(yeni.kitapBaslik),
      };
    });
    setHazirSayaci((n) => n + 1);
  }

  function kaliciRed(kod: number) {
    // 4401: token'ın süresi doldu (sunucu süre bitince kapatır). Öteki isteklerdeki 401 gibi
    // çıkış yapılır ve giriş sayfası "süren doldu" der.
    if (kod === 4401) oturumSuresiDoldu();
  }

  useBildirimSoketi(baglanacakToken, mesajGeldi, kaliciRed);

  const gecerli = kayit !== null && kayit.token === baglanacakToken ? kayit : null;

  function kapat(rezervasyonId: number) {
    setKayit((onceki) =>
      onceki ? { ...onceki, liste: onceki.liste.filter((b) => b.rezervasyonId !== rezervasyonId) } : onceki,
    );
  }

  const deger: BildirimBaglami = {
    bildirimler: gecerli?.liste ?? [],
    duyuru: gecerli?.duyuru ?? '',
    kapat,
    hazirSayaci,
  };
  return <BildirimContext.Provider value={deger}>{children}</BildirimContext.Provider>;
}
