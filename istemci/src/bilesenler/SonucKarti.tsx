import { KitapKapagi } from './KitapKapagi.tsx';

// Paneldeki ödünç ve iade işlemlerinin sonucu (iki form ve listedeki "İade al" aynı kartı kullanır).
export type IslemSonucu =
  | { tur: 'basari'; kitap: { id: number; baslik: string }; baslik: string; alt: string }
  | { tur: 'hata'; metin: string };

interface SonucKartiProps {
  sonuc: IslemSonucu;
}

// Başarıda yeşil kenar + kapak + iki satır; hatada kırmızı kenar + sunucunun mesajı.
// role="status": ekran okuyucu sonucu (yeni içerik gelince) kendiliğinden okur.
// Renk tek başına işaret değil: başlıkta ne olduğu yazıyor.
export function SonucKarti({ sonuc }: SonucKartiProps) {
  if (sonuc.tur === 'hata') {
    return (
      <div className="sonuc-karti sonuc-hata" role="status">
        <div>
          <p className="sonuc-baslik">İşlem yapılamadı</p>
          <p className="sonuc-alt">{sonuc.metin}</p>
        </div>
      </div>
    );
  }
  return (
    <div className="sonuc-karti sonuc-basari" role="status">
      <div className="sonuc-kapak kapak-44">
        <KitapKapagi kitap={sonuc.kitap} yazisiz />
      </div>
      <div>
        <p className="sonuc-baslik">{sonuc.baslik}</p>
        <p className="sonuc-alt">{sonuc.alt}</p>
      </div>
    </div>
  );
}
