import { code39Cubuklari } from '../barkod.ts';

interface BarkodProps {
  deger: string; // yalnız rakamlar (ör. "000002")
  etiket: string; // ekran okuyucu için, ör. "Üye numarası 2 barkodu"
}

const YUKSEKLIK = 60; // birim; genişlik CSS ile kartı doldurur

// Code 39 barkodu SVG olarak çizer: beyaz zemin, siyah çubuklar. role="img" +
// aria-label: ekran okuyucu çubukları tek tek değil, tek bir resim olarak okur.
export function Barkod({ deger, etiket }: BarkodProps) {
  const { cubuklar, toplamGenislik } = code39Cubuklari(deger);
  return (
    <svg
      className="barkod"
      viewBox={`0 0 ${toplamGenislik} ${YUKSEKLIK}`}
      preserveAspectRatio="none"
      shapeRendering="crispEdges"
      role="img"
      aria-label={etiket}
    >
      <rect width={toplamGenislik} height={YUKSEKLIK} fill="#FFFFFF" />
      {cubuklar.map((cubuk) => (
        <rect key={cubuk.x} x={cubuk.x} width={cubuk.genislik} height={YUKSEKLIK} fill="#000000" />
      ))}
    </svg>
  );
}
