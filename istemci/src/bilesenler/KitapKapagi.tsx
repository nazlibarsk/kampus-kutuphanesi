interface KitapKapagiProps {
  // Katalog ve detayda Kitap nesnesinin kendisi verilir; Hesabım'da ödünç/rezervasyon
  // kaydından kitapId + başlık (yazar yok, kapakta yalnız başlık görünür).
  kitap: { id: number; baslik: string; yazar?: string };
  yazisiz?: boolean; // küçük kapaklar (44px, 30px): yazı yok, yalnız renk ve desen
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
      {!yazisiz && <span className="kapak-baslik">{kitap.baslik}</span>}
      {!yazisiz && kitap.yazar && <span className="kapak-yazar">{kitap.yazar}</span>}
    </div>
  );
}
