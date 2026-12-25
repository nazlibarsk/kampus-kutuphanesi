import { useVeri } from '../hooks/useVeri.ts';
import { kitaplariGetir } from '../api/kitaplar.ts';
import type { Kitap } from '../tipler.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';

// '/' rotası: GET /kitaplar ile ilk sayfadaki kitapları listeler.
// Üç durumdan hangisindeyse (yukleniyor/hata/basarili) ona göre render eder.
// Kategori seçici, sayfa düğmeleri ve KitapKarti Adım 11'de eklenecek.
export function KatalogSayfasi() {
  const durum = useVeri<Kitap[]>((signal) => kitaplariGetir(signal), []);

  if (durum.tur === 'yukleniyor') {
    return <Yukleniyor />;
  }
  if (durum.tur === 'hata') {
    return <HataMesaji mesaj={durum.mesaj} />;
  }

  return (
    <section className="bolum">
      <h2>Katalog</h2>
      {durum.veri.length === 0 ? (
        <p>Katalogda henüz kitap yok.</p>
      ) : (
        <ul>
          {durum.veri.map((kitap) => (
            <li key={kitap.id}>
              {kitap.baslik} — {kitap.yazar}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
