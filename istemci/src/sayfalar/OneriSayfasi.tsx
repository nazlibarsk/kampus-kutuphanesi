import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router';
import { kitapOnerisiGetir } from '../api/kitaplar.ts';
import { ApiHatasi, hataMetni, noktali } from '../api/istemci.ts';
import { KATEGORILER } from '../kategoriler.ts';
import type { KitapDetay } from '../tipler.ts';
import { KitapKapagi } from '../bilesenler/KitapKapagi.tsx';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';

// "Başka öner" her basışta yeni bir istek ister; haric o an ekrandaki kitap (tekrar gelmesin).
interface Istek {
  sayac: number;
  haric: number | null;
}

// '/ne-okusam' rotası, ziyaretçi dahil herkese açık. Sunucu rafta, kimseye ayrılmamış nüshası olan
// kitaplardan rastgele birini seçer (GET /kitaplar/oneri). Seçilen tür adreste (?kategori=):
// sayfa yenilenince ya da bağlantı paylaşılınca korunur, geri düğmesi önceki türe döner.
//
// useVeri yerine kendi state'i: useVeri her yeni istekte "yükleniyor"a geçip kartı kaldırırdı
// (sayfa zıplardı). Burada yeni kitap gelene kadar eski kart ekranda kalır, düğmeler beklemede.
export function OneriSayfasi() {
  const [parametreler, setParametreler] = useSearchParams();
  const kategori = parametreler.get('kategori') ?? '';

  const [kitap, setKitap] = useState<KitapDetay | null>(null);
  const [yukleniyor, setYukleniyor] = useState(true);
  const [bos, setBos] = useState(false); // 404: bu türde rafta kitap yok
  const [hata, setHata] = useState<string | null>(null);
  const [istek, setIstek] = useState<Istek>({ sayac: 0, haric: null });

  useEffect(() => {
    const kontrol = new AbortController();
    async function getir() {
      setYukleniyor(true);
      try {
        const yeni = await kitapOnerisiGetir(kategori, istek.haric, kontrol.signal);
        setKitap(yeni);
        setBos(false);
        setHata(null);
      } catch (e) {
        if (e instanceof DOMException && e.name === 'AbortError') return; // yeni istek başladı
        if (e instanceof ApiHatasi && e.status === 404) {
          setKitap(null);
          setBos(true);
          setHata(null);
        } else {
          setHata(hataMetni(e)); // ör. sunucuya ulaşılamadı; eski kart (varsa) kalır
        }
      }
      setYukleniyor(false);
    }
    getir();
    return () => kontrol.abort();
  }, [kategori, istek]);

  // Kategori değişince adres değişir, efekt yeni istek atar. Seçili düğmeye basmak bir şey yapmaz.
  function kategoriDegistir(yeniKategori: string) {
    if (yeniKategori === kategori) return;
    setParametreler(yeniKategori ? { kategori: yeniKategori } : {});
  }

  // Düğme disabled yapılmaz (odak kaybolmasın, klavyeyle art arda basılabilsin): istek sürerken
  // basış yok sayılır, aria-disabled ekran okuyucuya bildirir.
  function baskaOner() {
    if (yukleniyor) return;
    setIstek((onceki) => ({ sayac: onceki.sayac + 1, haric: kitap?.id ?? null }));
  }

  const bilinmeyenKategori = kategori !== '' && !KATEGORILER.includes(kategori);
  const dugmeler = ['', ...KATEGORILER, ...(bilinmeyenKategori ? [kategori] : [])];

  return (
    <section className="bolum oneri-sayfasi">
      <Link to="/" className="geri-baglanti">
        ‹ Kataloğa dön
      </Link>
      <h2>Bugün ne okusam?</h2>
      <p className="sayfa-slogani">Sen türünü seç, kitabı biz bulalım. Hepsi şu an rafta.</p>

      {/* Seçili tür aria-pressed="true" (katalogdaki düğmelerle aynı) */}
      <div className="kategori-dugmeleri" role="group" aria-label="Tür">
        {dugmeler.map((ad) => (
          <button key={ad} type="button" aria-pressed={ad === kategori} onClick={() => kategoriDegistir(ad)}>
            {ad === '' ? 'Fark etmez' : ad}
          </button>
        ))}
      </div>

      {/* Yeni kitabın adı ekran okuyucuya bildirilir. Bölge hep yerinde durur: sonradan eklenen
          canlı bölgeyi ekran okuyucu kaçırabilir. */}
      <p className="ekran-okuyucu" role="status">
        {kitap && !yukleniyor ? noktali(`Önerilen kitap: ${kitap.baslik}, ${kitap.yazar}`) : ''}
      </p>

      {hata && <HataMesaji mesaj={hata} />}

      {kitap ? (
        <article className="oneri-karti" aria-busy={yukleniyor}>
          <div className="oneri-kapak-alani">
            {/* key: yeni kitapta kapak yeniden kurulur, CSS animasyonu bir kez çalışır */}
            <div className="oneri-kapak" key={kitap.id}>
              <KitapKapagi kitap={kitap} />
            </div>
          </div>
          <div className="oneri-bilgi">
            <h3>{kitap.baslik}</h3>
            <p className="kitap-yazar">{kitap.yazar}</p>
            <ul className="kitap-etiketleri">
              <li>{kitap.kategori}</li>
              <li>{kitap.yayinYili}</li>
            </ul>
            {/* Özetin ilk iki satırı (kitap detayındaki gibi, sonu …); özeti yoksa paragraf yok */}
            {kitap.ozet?.trim() && <p className="kitap-ozet-kisa">{kitap.ozet}</p>}
            <p className="oneri-rafta">
              Rafta {kitap.raftaSayisi} / {kitap.nushalar.length}
            </p>
            <div className="oneri-dugmeler">
              <Link to={`/kitaplar/${kitap.id}`} className="dolu-dugme">
                Kitaba git
              </Link>
              <button type="button" className="ikincil-dugme" onClick={baskaOner} aria-disabled={yukleniyor}>
                {yukleniyor ? 'Aranıyor…' : 'Başka öner'}
              </button>
            </div>
          </div>
        </article>
      ) : bos ? (
        <div className="oneri-bos kart">
          <p>{kategori ? 'Bu türde şu an rafta kitap yok.' : 'Şu an rafta kitap yok.'}</p>
          {kategori && (
            <button type="button" className="dolu-dugme" onClick={() => kategoriDegistir('')}>
              Fark etmez
            </button>
          )}
        </div>
      ) : (
        // İlk yükleme: kartla aynı yükseklikte boş alan, kitap gelince sayfa aşağı kaymaz
        !hata && (
          <div className="oneri-karti oneri-karti-bekliyor">
            <Yukleniyor />
          </div>
        )
      )}
    </section>
  );
}
