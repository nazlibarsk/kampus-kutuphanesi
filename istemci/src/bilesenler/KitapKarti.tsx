import { Link, useLocation } from 'react-router';
import type { Kitap } from '../tipler.ts';

interface KitapKartiProps {
  kitap: Kitap;
}

// Katalogdaki tek kitap. Başlık detay sayfasına giden bir Link'tir: tıklanınca
// sayfa yeniden yüklenmez, yalnız adres /kitaplar/{id} olur.
// Rafta bilgisi kartta yok (liste uç noktası nüsha döndürmez); detayda görünür.
export function KitapKarti({ kitap }: KitapKartiProps) {
  // Detaydaki "Kataloğa dön" aynı kategori ve sayfaya dönebilsin diye katalog adresi
  // gizli state olarak taşınır (URL'ye yazılmaz).
  const konum = useLocation();
  return (
    <article className="kitap-karti">
      <h3>
        <Link
          to={`/kitaplar/${kitap.id}`}
          state={{ katalogAdresi: konum.pathname + konum.search }}
        >
          {kitap.baslik}
        </Link>
      </h3>
      <p>{kitap.yazar}</p>
      <p>
        {kitap.yayinYili} · {kitap.kategori}
      </p>
    </article>
  );
}
