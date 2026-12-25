import type { Kitap } from '../tipler.ts';

interface KitapKapagiProps {
  kitap: Kitap;
}

// CSS ile çizilen kitap kapağı (resim dosyası yok). Renk kitap.id % 6'dan, desen
// kitap.id % 4'ten seçilir: aynı kitap her yerde aynı kapakla görünür.
// aria-hidden: başlık ve yazar kapağın yanında metin olarak da var; ekran okuyucu
// başlığı iki kez okumasın.
export function KitapKapagi({ kitap }: KitapKapagiProps) {
  return (
    <div
      className={`kitap-kapagi kapak-renk-${kitap.id % 6} kapak-desen-${kitap.id % 4}`}
      aria-hidden="true"
    >
      <span className="kapak-baslik">{kitap.baslik}</span>
      <span className="kapak-yazar">{kitap.yazar}</span>
    </div>
  );
}
