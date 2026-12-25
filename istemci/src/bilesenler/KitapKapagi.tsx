interface KitapKapagiProps {
  // Katalog ve detayda Kitap nesnesinin kendisi verilir; Hesabım'da ödünç/rezervasyon
  // kaydından kitapId + başlık (yazar yok, kapakta yalnız başlık görünür).
  kitap: { id: number; baslik: string; yazar?: string };
  yazisiz?: boolean; // küçük kapaklar (44px, 30px): yazı yok, yalnız renk ve desen
}

const UZUN_KELIME = 11; // bundan uzun kelime varsa başlık yazısı küçülür

// Başlıktaki en uzun kelimenin harf sayısı. [...kelime]: "İ" gibi harfler de tek sayılır.
function enUzunKelime(baslik: string): number {
  return Math.max(0, ...baslik.split(/\s+/).map((kelime) => [...kelime].length));
}

// CSS ile çizilen kitap kapağı (resim dosyası yok). Renk kitap.id % 6'dan, desen
// kitap.id % 4'ten seçilir: aynı kitap her yerde aynı kapakla görünür.
// aria-hidden: başlık ve yazar kapağın yanında metin olarak da var; ekran okuyucu
// başlığı iki kez okumasın.
export function KitapKapagi({ kitap, yazisiz = false }: KitapKapagiProps) {
  return (
    <div
      className={`kitap-kapagi kapak-renk-${kitap.id % 6} kapak-desen-${kitap.id % 4}`}
      aria-hidden="true"
    >
      {/* Kelimeler ortadan bölünmez: "Tutunamayanlar" (14 harf) gibi uzun kelimede yazı küçülür */}
      {!yazisiz && (
        <span className={enUzunKelime(kitap.baslik) > UZUN_KELIME ? 'kapak-baslik kapak-baslik-uzun' : 'kapak-baslik'}>
          {kitap.baslik}
        </span>
      )}
      {!yazisiz && kitap.yazar && <span className="kapak-yazar">{kitap.yazar}</span>}
    </div>
  );
}
