import { code39Cubuklari, code39Destekler } from '../barkod.ts';

interface BarkodProps {
  deger: string; // ör. "000002" (üye no) ya da "B002-1" (nüsha)
  etiket: string; // ekran okuyucu için, ör. "Üye numarası 2 barkodu", "Kitap barkodu B002-1"
}

const YUKSEKLIK = 60; // birim; genişlik CSS ile kartı doldurur

// Code 39 barkodu SVG olarak çizer: beyaz zemin, siyah çubuklar. role="img" +
// aria-label: ekran okuyucu çubukları tek tek değil, tek bir resim olarak okur.
// Metinde Code 39'un bilmediği bir karakter varsa (küçük harf, Ş …) hiçbir şey çizilmez;
// metin çağıran bileşende zaten yazılıdır (yanlış barkod çizmektense hiç çizmemek).
export function Barkod({ deger, etiket }: BarkodProps) {
  if (!code39Destekler(deger)) return null;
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
