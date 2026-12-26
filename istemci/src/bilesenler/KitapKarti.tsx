import { Link, useLocation } from 'react-router';
import type { Kitap } from '../tipler.ts';
import { KitapKapagi } from './KitapKapagi.tsx';

interface KitapKartiProps {
  kitap: Kitap;
}

// Katalogdaki tek kitap. Kartın tamamı detay sayfasına giden tek bir Link'tir:
// tıklanınca sayfa yeniden yüklenmez, yalnız adres /kitaplar/{id} olur.
// Rafta bilgisi kartta yok (liste raftaSayisi döndürse de kart kullanmaz); detayda görünür.
export function KitapKarti({ kitap }: KitapKartiProps) {
  // Detaydaki "Kataloğa dön" aynı kategori ve sayfaya dönebilsin diye katalog adresi
  // gizli state olarak taşınır (URL'ye yazılmaz).
  const konum = useLocation();
  return (
    <Link
      to={`/kitaplar/${kitap.id}`}
      state={{ katalogAdresi: konum.pathname + konum.search }}
      className="kitap-karti"
    >
      <KitapKapagi kitap={kitap} />
      {/* Henüz gelmemiş kitap (beklenen tarihi dolu; sunucu ilk nüshada boşaltır) */}
      {kitap.beklenenTarih !== null && <span className="rozet rozet-yakinda kart-rozeti">Yakında</span>}
      <h3>{kitap.baslik}</h3>
      <p>
        {/* Yazar ekranda yalnız kapakta (aria-hidden); ekran okuyucu buradan okur */}
        <span className="ekran-okuyucu">{kitap.yazar} · </span>
        {kitap.yayinYili} · {kitap.kategori}
      </p>
    </Link>
  );
}
