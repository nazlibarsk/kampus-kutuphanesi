import { useEffect, useRef } from 'react';
import { wsUrl } from '../api/ws.ts';
import type { BildirimMesaji } from '../tipler.ts';

const AZAMI_GECIKME_MS = 30_000;
// Sunucu bu kodlarla kapatırsa yeniden denemek işe yaramaz: 4401 token geçersiz ya da süresi doldu,
// 4403 üye değil, 1008 izinsiz Origin. Ötekiler (sunucu kapandı, ağ koptu) geçicidir.
const KALICI_RED_KODLARI = [4401, 4403, 1008];

// Sunucudan gelen veriyi yalnız beklenen biçimdeyse kabul eder (bozuk mesaj ekranı çökertmesin).
function mesajiCoz(veri: unknown): BildirimMesaji | null {
  if (typeof veri !== 'string') return null;
  try {
    const m = JSON.parse(veri);
    if (m?.tip === 'baglandi') return { tip: 'baglandi' };
    if (m?.tip === 'rezervasyon_hazir' && typeof m.rezervasyonId === 'number' && typeof m.kitapBaslik === 'string') {
      return { tip: 'rezervasyon_hazir', rezervasyonId: m.rezervasyonId, kitapBaslik: m.kitapBaslik };
    }
  } catch {
    // JSON değil: yok say
  }
  return null;
}

// Canlı bildirim bağlantısı (ders hafta13 useWebSocket kalıbı). token null ise bağlanmaz; token
// değişince (giriş, çıkış) eski bağlantı kapanır. Token adrese yazılmaz: bağlantı açılınca ilk mesajla
// gönderilir. Koparsa 1 sn, 2 sn, 4 sn ... en çok 30 sn arayla yeniden dener; sayaç ancak sunucu
// "baglandi" deyince sıfırlanır (soketin açılması token'ın kabul edildiği anlamına gelmez).
// onKaliciRed: sunucu kalıcı kodla kapattı (ör. 4401 süre doldu); yeniden denenmez.
export function useBildirimSoketi(
  token: string | null,
  onMesaj: (mesaj: BildirimMesaji) => void,
  onKaliciRed: (kod: number) => void,
) {
  // Geri çağırmalar her render'da yeni fonksiyondur; bağlantı onlar yüzünden yeniden kurulmasın.
  const onMesajRef = useRef(onMesaj);
  const onKaliciRedRef = useRef(onKaliciRed);
  useEffect(() => {
    onMesajRef.current = onMesaj;
    onKaliciRedRef.current = onKaliciRed;
  });

  useEffect(() => {
    if (!token) return;
    let kapatildi = false; // temizlendi (çıkış, unmount): yeniden deneme yok
    let deneme = 0;
    let zamanlayici: ReturnType<typeof setTimeout> | undefined;
    let soket: WebSocket | null = null;

    function baglan() {
      const yeni = new WebSocket(wsUrl('/ws/bildirimler'));
      soket = yeni;
      yeni.onopen = () => yeni.send(JSON.stringify({ tip: 'kimlik', token }));
      yeni.onmessage = (olay) => {
        const mesaj = mesajiCoz(olay.data);
        if (mesaj === null) return;
        if (mesaj.tip === 'baglandi') deneme = 0;
        onMesajRef.current(mesaj);
      };
      yeni.onclose = (olay) => {
        if (kapatildi) return;
        if (KALICI_RED_KODLARI.includes(olay.code)) {
          onKaliciRedRef.current(olay.code);
          return;
        }
        const gecikme = Math.min(1000 * 2 ** deneme, AZAMI_GECIKME_MS);
        deneme += 1;
        zamanlayici = setTimeout(baglan, gecikme);
      };
    }

    baglan();
    return () => {
      kapatildi = true;
      clearTimeout(zamanlayici);
      soket?.close();
    };
  }, [token]);
}
