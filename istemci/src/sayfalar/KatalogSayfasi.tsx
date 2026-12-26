import { useRef, useState, type FormEvent } from 'react';
import { Link, useLocation, useSearchParams } from 'react-router';
import { useVeri } from '../hooks/useVeri.ts';
import { ARAMA_SINIRI, kitaplariGetir, SAYFA_BOYUTU, sayfaNumarasi } from '../api/kitaplar.ts';
import { KATEGORILER } from '../kategoriler.ts';
import { SITE_SLOGANI } from '../site.ts';
import type { Kitap } from '../tipler.ts';
import { KitapKarti } from '../bilesenler/KitapKarti.tsx';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';

// '/' rotası. Kategori, arama (q) ve sayfa URL'de tutulur (useSearchParams): sayfa yenilenince
// ya da bağlantı paylaşılınca görünüm korunur. setParametreler tarih kaydına yeni
// bir giriş EKLER; tarayıcının geri düğmesi önceki listeye döner.
export function KatalogSayfasi() {
  const [parametreler, setParametreler] = useSearchParams();
  const kategori = parametreler.get('kategori') ?? '';
  // Adresten 100 karakterden uzun q gelirse kırpılır (sunucuya 422'lik istek gitmez)
  const q = (parametreler.get('q') ?? '').trim().slice(0, ARAMA_SINIRI);
  const sayfa = sayfaNumarasi(parametreler.get('sayfa'));
  // Kitap silindikten sonra KitapYonetimi buraya { bilgi: '"..." silindi.' } ile gelir.
  // Kategori/sayfa değişince yeni tarih kaydında state olmadığı için mesaj kaybolur.
  const bilgi = (useLocation().state as { bilgi?: unknown } | null)?.bilgi;

  // Kutudaki yazı (kontrollü form). Arama yalnız "Ara"ya ya da Enter'a basınca adrese yazılır;
  // her harfte istek gitmez. Adresteki q değişince (geri düğmesi, "Aramayı temizle") kutu da
  // ona döner: önceki q saklanır, değiştiyse render sırasında güncellenir (efekt gerekmez).
  const [yazilan, setYazilan] = useState(q);
  const [oncekiQ, setOncekiQ] = useState(q);
  if (q !== oncekiQ) {
    setOncekiQ(q);
    setYazilan(q);
  }
  const aramaKutusu = useRef<HTMLInputElement>(null);

  const durum = useVeri<Kitap[]>(
    (signal) => kitaplariGetir({ kategori, sayfa, q }, signal),
    [kategori, sayfa, q],
  );

  // Adresi kurar: boş değerler adrese yazılmaz; her değişiklikte 1. sayfa.
  function adresiGuncelle(yeniKategori: string, yeniQ: string) {
    const yeni = new URLSearchParams();
    if (yeniKategori) yeni.set('kategori', yeniKategori);
    if (yeniQ) yeni.set('q', yeniQ);
    yeni.set('sayfa', '1');
    // Aynı arama tekrar gönderilirse tarih kaydına gereksiz giriş eklenmez
    if (yeni.toString() !== parametreler.toString()) {
      setParametreler(yeni);
    }
  }

  function aramaGonder(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    adresiGuncelle(kategori, yazilan.trim());
  }

  function aramayiTemizle() {
    setYazilan('');
    adresiGuncelle(kategori, '');
    aramaKutusu.current?.focus();
  }

  // Kategori değişince 1. sayfaya dönülür, arama korunur; "Tümü" seçilince kategori adresten çıkar.
  // Zaten seçili düğmeye basılırsa hiçbir şey olmaz (eski açılır listedeki gibi):
  // tarih kaydına gereksiz giriş eklenmez, geri düğmesi aynı çalışır.
  function kategoriDegistir(yeniKategori: string) {
    if (yeniKategori === kategori) return;
    adresiGuncelle(yeniKategori, q);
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

      {/* E4 metin araması: başlık ya da yazar (sunucuda büyük/küçük harf ve Türkçe harf fark etmez) */}
      <form className="katalog-arama" role="search" onSubmit={aramaGonder}>
        <label htmlFor="katalog-arama-kutusu" className="ekran-okuyucu">
          Kitap adı ya da yazar
        </label>
        <input
          id="katalog-arama-kutusu"
          ref={aramaKutusu}
          type="search"
          placeholder="Kitap adı ya da yazar"
          maxLength={ARAMA_SINIRI}
          autoComplete="off"
          value={yazilan}
          onChange={(e) => setYazilan(e.target.value)}
        />
        <button type="submit">Ara</button>
      </form>
      {/* Rastgele kitap önerisi; seçili tür varsa o türle açılır */}
      <Link
        to={kategori ? `/ne-okusam?${new URLSearchParams({ kategori }).toString()}` : '/ne-okusam'}
        className="ne-okusam-baglantisi"
      >
        Bugün ne okusam?
      </Link>
      {q && (
        <div className="arama-bilgisi">
          <p>“{q}” için sonuçlar</p>
          <button type="button" className="ikincil-dugme" onClick={aramayiTemizle}>
            Aramayı temizle
          </button>
        </div>
      )}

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
              : q
                ? 'Aramana uyan kitap yok.'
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

      {/* Sonraki: dönen liste 20'den kısaysa son sayfa (aramada da aynı kural) */}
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
