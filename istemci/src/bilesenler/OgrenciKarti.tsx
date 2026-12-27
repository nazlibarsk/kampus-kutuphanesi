import { uyeNumarasiMetni } from '../barkod.ts';
import { Barkod } from './Barkod.tsx';
import { Amblem } from './Amblem.tsx';
import { KURUM_ADI } from '../site.ts';
import { SiteAdi } from './SiteAdi.tsx';

interface OgrenciKartiProps {
  ad: string; // profildeki ad soyad; boşsa öğrenci numarası (çağıran seçer)
  uyeNo: number; // = kullanıcı kimliği (token'daki sub); barkod bundan üretilir
  okulNo: string; // = kullanıcı adı (öğrenci, öğrenci numarasıyla giriş yapar); küçük satır olarak
  bolum?: string | null; // profildeki bölüm; boşsa satır yok
  ayinOkuru?: string | null; // Okur Ligi: geçen ayın ilk 3'ündeyse "Kasım 2026"; boşsa rozet yok
}

// Hesabım'daki dijital öğrenci kartı. Barkod giriş yapan üyenin numarasından üretilir
// (6 haneye tamamlanır); kütüphaneci paneldeki "Üye numarası" kutusuna 000002 de
// yazsa 2 de yazsa aynı üye bulunur.
export function OgrenciKarti({ ad, uyeNo, okulNo, bolum, ayinOkuru }: OgrenciKartiProps) {
  const numara = uyeNumarasiMetni(uyeNo);
  return (
    <div className="ogrenci-karti">
      <div className="ogrenci-karti-serit">
        <span className="serit-marka">
          <Amblem boyut={34} />
          <span className="serit-marka-ad">
            <span className="serit-ad">
              <SiteAdi />
            </span>
            <span className="serit-kurum">{KURUM_ADI}</span>
          </span>
        </span>
        <span>Öğrenci Kartı</span>
      </div>
      <div className="ogrenci-karti-govde">
        <div className="ogrenci-karti-bilgi">
          <div>
            <span className="ogrenci-karti-etiket">Ad</span>
            <strong>{ad}</strong>
            <span className="ogrenci-karti-okul-no">Öğrenci no {okulNo}</span>
            {bolum && <span className="ogrenci-karti-bolum">{bolum}</span>}
            {ayinOkuru && <span className="ayin-okuru-rozeti">{ayinOkuru} Ayın Okuru</span>}
          </div>
          <div className="ogrenci-karti-no">
            <span className="ogrenci-karti-etiket">Üye no</span>
            <strong>{uyeNo}</strong>
          </div>
        </div>
        <Barkod deger={numara} etiket={`Üye numarası ${uyeNo} barkodu`} />
        <p className="barkod-numara">{numara}</p>
      </div>
    </div>
  );
}
