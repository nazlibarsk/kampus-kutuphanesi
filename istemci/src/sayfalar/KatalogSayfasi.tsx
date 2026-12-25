import { useLocation, useSearchParams } from 'react-router';
import { useVeri } from '../hooks/useVeri.ts';
import { kitaplariGetir, SAYFA_BOYUTU } from '../api/kitaplar.ts';
import { KATEGORILER } from '../kategoriler.ts';
import { SITE_SLOGANI } from '../site.ts';
import type { Kitap } from '../tipler.ts';
import { KitapKarti } from '../bilesenler/KitapKarti.tsx';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';

// Adresteki ?sayfa= değeri pozitif tam sayı değilse (abc, 0, -2, boş) 1 sayılır;
// böylece sunucuya 422 alacak bir istek gitmez.
function sayfaNumarasi(deger: string | null): number {
  const sayi = Number(deger);
  return Number.isInteger(sayi) && sayi >= 1 ? sayi : 1;
}

// '/' rotası. Kategori ve sayfa URL'de tutulur (useSearchParams): sayfa yenilenince
// ya da bağlantı paylaşılınca görünüm korunur. setParametreler tarih kaydına yeni
// bir giriş EKLER; tarayıcının geri düğmesi önceki listeye döner.
export function KatalogSayfasi() {
  const [parametreler, setParametreler] = useSearchParams();
  const kategori = parametreler.get('kategori') ?? '';
  const sayfa = sayfaNumarasi(parametreler.get('sayfa'));
  // Kitap silindikten sonra KitapYonetimi buraya { bilgi: '"..." silindi.' } ile gelir.
  // Kategori/sayfa değişince yeni tarih kaydında state olmadığı için mesaj kaybolur.
  const bilgi = (useLocation().state as { bilgi?: unknown } | null)?.bilgi;

  const durum = useVeri<Kitap[]>(
    (signal) => kitaplariGetir({ kategori, sayfa }, signal),
    [kategori, sayfa],
  );

  // Kategori değişince 1. sayfaya dönülür; "Tümü" seçilince kategori adresten çıkar.
  // Zaten seçili düğmeye basılırsa hiçbir şey olmaz (eski açılır listedeki gibi):
  // tarih kaydına gereksiz giriş eklenmez, geri düğmesi aynı çalışır.
  function kategoriDegistir(yeniKategori: string) {
    if (yeniKategori === kategori) return;
    setParametreler(yeniKategori ? { kategori: yeniKategori, sayfa: '1' } : { sayfa: '1' });
  }

  function sayfayaGit(yeniSayfa: number) {
    const yeni = new URLSearchParams(parametreler);
    yeni.set('sayfa', String(yeniSayfa));
    setParametreler(yeni);
  }

  // Adresten listede olmayan bir kategori gelirse o da seçili düğme olarak görünsün
  // (yoksa "Tümü" seçili görünürken liste süzülmüş olurdu).
  const bilinmeyenKategori = kategori !== '' && !KATEGORILER.includes(kategori);
  const dugmeler = ['', ...KATEGORILER, ...(bilinmeyenKategori ? [kategori] : [])];
  const sonrakiVar = durum.tur === 'basarili' && durum.veri.length === SAYFA_BOYUTU;

  return (
    <section className="bolum">
      <h2>Katalog</h2>
      <p className="sayfa-slogani">{SITE_SLOGANI}</p>
      {typeof bilgi === 'string' && <p className="bilgi" role="status">{bilgi}</p>}

      {/* Kategori düğmeleri: seçili olan aria-pressed="true" (ekran okuyucu "basılı" der) */}
      <div className="kategori-dugmeleri" role="group" aria-label="Kategori">
        {dugmeler.map((ad) => (
          <button
            key={ad}
            type="button"
            aria-pressed={ad === kategori}
            onClick={() => kategoriDegistir(ad)}
          >
            {ad === '' ? 'Tümü' : ad}
          </button>
        ))}
      </div>

      {durum.tur === 'yukleniyor' && <Yukleniyor />}
      {durum.tur === 'hata' && <HataMesaji mesaj={durum.mesaj} />}
      {durum.tur === 'basarili' &&
        (durum.veri.length === 0 ? (
          <p>
            {sayfa > 1
              ? 'Bu sayfada kitap yok.'
              : kategori
                ? 'Bu kategoride kitap yok.'
                : 'Katalogda henüz kitap yok.'}
          </p>
        ) : (
          <div className="kitap-listesi">
            {durum.veri.map((kitap) => (
              <KitapKarti key={kitap.id} kitap={kitap} />
            ))}
          </div>
        ))}

      <nav className="sayfalama" aria-label="Sayfalar">
        <button type="button" disabled={sayfa <= 1} onClick={() => sayfayaGit(sayfa - 1)}>
          ‹ Önceki
        </button>
        <span>Sayfa {sayfa}</span>
        <button type="button" disabled={!sonrakiVar} onClick={() => sayfayaGit(sayfa + 1)}>
          Sonraki ›
        </button>
      </nav>
    </section>
  );
}
