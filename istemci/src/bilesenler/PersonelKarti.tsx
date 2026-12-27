import { Amblem } from './Amblem.tsx';
import { KURUM_ADI } from '../site.ts';
import { SiteAdi } from './SiteAdi.tsx';

interface PersonelKartiProps {
  ad: string; // profildeki ad soyad; boşsa "Personel" (çağıran seçer)
  ePosta: string; // giriş adresi (kullanıcı adı)
}

// Profilim'de kütüphanecinin kartı: öğrenci kartının düzeni, yeşil şerit, barkod yok
// (barkod üye numarasıdır; kütüphaneciye ödünç verilmez).
export function PersonelKarti({ ad, ePosta }: PersonelKartiProps) {
  return (
    <div className="ogrenci-karti personel-karti">
      <div className="ogrenci-karti-serit personel-karti-serit">
        <span className="serit-marka">
          <Amblem boyut={34} />
          <span className="serit-marka-ad">
            <span className="serit-ad">
              <SiteAdi />
            </span>
            <span className="serit-kurum">{KURUM_ADI}</span>
          </span>
        </span>
        <span>Personel Kartı</span>
      </div>
      <div className="personel-karti-govde">
        <span className="personel-karti-harf" aria-hidden="true">
          {ad.charAt(0).toLocaleUpperCase('tr-TR')}
        </span>
        <div className="personel-karti-bilgi">
          <strong>{ad}</strong>
          <span>Kütüphaneci</span>
          <span className="personel-karti-e-posta">{ePosta}</span>
        </div>
      </div>
    </div>
  );
}
