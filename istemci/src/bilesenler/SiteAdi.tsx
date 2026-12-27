import { SITE_ADI, SITE_ADI_OKUNUS } from '../site.ts';

interface SiteAdiProps {
  renkli?: boolean; // menü ve giriş ekranı: K, T, Ü koyu lacivert, öteki harfler mavi
  ek?: string; // adın hemen arkasına gelen ek: "'e" → "KiTapÜs'e hoş geldin"
}

// Sitenin görünen adı. Ekranda "KiTapÜs" (büyük K, T, Ü harfleri KTÜ'yü oluşturur); ekran okuyucu
// harf harf değil "Kitapüs" diye okusun diye görünen yazı aria-hidden, okunan ad ayrı ve görünmez.
// Renkli hâlde her harf ayrı <span>; JSX'te aralarında boşluk olmadığı için harfler bitişik kalır.
// Hangi harfin vurgulanacağı addan çıkar: büyük harfler (tr-TR'de "i" büyüyünce "İ" olur, eşit değil).
export function SiteAdi({ renkli = false, ek = '' }: SiteAdiProps) {
  return (
    <span className="site-adi">
      <span aria-hidden="true">
        {renkli
          ? [...SITE_ADI].map((harf, sira) => (
              <span
                key={sira}
                className={harf === harf.toLocaleUpperCase('tr-TR') ? 'site-adi-ktu' : 'site-adi-harf'}
              >
                {harf}
              </span>
            ))
          : SITE_ADI}
        {ek}
      </span>
      <span className="ekran-okuyucu">
        {SITE_ADI_OKUNUS}
        {ek}
      </span>
    </span>
  );
}
