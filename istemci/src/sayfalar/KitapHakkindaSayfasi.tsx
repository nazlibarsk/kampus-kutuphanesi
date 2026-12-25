import { Link, useLocation, useParams } from 'react-router';
import { useVeri } from '../hooks/useVeri.ts';
import { kitapGetir, kitaplariGetir } from '../api/kitaplar.ts';
import type { Kitap, KitapDetay } from '../tipler.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { KitapKapagi } from '../bilesenler/KitapKapagi.tsx';
import { KitapKarti } from '../bilesenler/KitapKarti.tsx';

// "Bu türden başka kitaplar" bölümünde en çok kaç kitap gösterilir
const BENZER_SAYISI = 4;

// Özet paragraflara boş satırlardan bölünür. Her paragraf düz metin olarak basılır
// (React metni kaçışlı yazar; HTML olarak yorumlanmaz).
function paragraflar(ozet: string): string[] {
  return ozet
    .split(/\n\s*\n/)
    .map((p) => p.trim())
    .filter((p) => p !== '');
}

// '/kitaplar/:id/hakkinda' rotası (giriş gerekmez). Kitap sayfasından gelinirse katalog
// adresi state'te taşınır; "Kitap sayfasına dön" onu geri verir, böylece oradaki
// "Kataloğa dön" yine aynı kategori ve sayfaya döner.
export function KitapHakkindaSayfasi() {
  const { id: idMetni } = useParams();
  const id = Number(idMetni);
  const state = useLocation().state;

  if (!Number.isInteger(id) || id <= 0) {
    return (
      <section className="bolum">
        <HataMesaji mesaj="Kitap bulunamadı." />
        <Link to="/" className="geri-baglanti">
          ‹ Kataloğa dön
        </Link>
      </section>
    );
  }
  return <KitapHakkinda key={id} id={id} state={state} />;
}

interface KitapHakkindaProps {
  id: number;
  state: unknown;
}

function KitapHakkinda({ id, state }: KitapHakkindaProps) {
  const durum = useVeri<KitapDetay>((signal) => kitapGetir(id, signal), [id]);

  return (
    <section className="bolum odunc-detay">
      <Link to={`/kitaplar/${id}`} state={state} className="geri-baglanti">
        ‹ Kitap sayfasına dön
      </Link>

      {durum.tur === 'yukleniyor' && <Yukleniyor />}
      {durum.tur === 'hata' && <HataMesaji mesaj={durum.mesaj} />}
      {durum.tur === 'basarili' && (
        <>
          <div className="odunc-detay-izgara">
            <div className="odunc-detay-kapak">
              <KitapKapagi kitap={durum.veri} />
              <dl className="kitap-kunye">
                <div>
                  <dt>Yıl</dt>
                  <dd>{durum.veri.yayinYili}</dd>
                </div>
                <div>
                  <dt>Tür</dt>
                  <dd>{durum.veri.kategori}</dd>
                </div>
                <div>
                  <dt>ISBN</dt>
                  <dd>{durum.veri.isbn}</dd>
                </div>
              </dl>
            </div>

            <div className="odunc-detay-icerik">
              <h2>{durum.veri.baslik}</h2>
              <p className="kitap-yazar">{durum.veri.yazar}</p>
              {durum.veri.ozet?.trim() ? (
                <div className="kitap-ozet-tam">
                  {/* Paragrafların kimliği yok ve sırası hiç değişmez; bu yüzden key olarak sıra kullanıldı */}
                  {paragraflar(durum.veri.ozet).map((paragraf, sira) => (
                    <p key={sira}>{paragraf}</p>
                  ))}
                </div>
              ) : (
                <p className="satir-alt">Bu kitap için henüz özet yazılmadı.</p>
              )}
            </div>
          </div>

          <BenzerKitaplar kitap={durum.veri} />
        </>
      )}
    </section>
  );
}

// Aynı kategoriden, bu kitap dışında en çok 4 kitap (var olan katalog uç noktası, 1. sayfa).
// Ek bilgi olduğu için yüklenirken ya da hata olursa bölüm gösterilmez; kitap yoksa da gizli.
function BenzerKitaplar({ kitap }: { kitap: Kitap }) {
  const durum = useVeri<Kitap[]>(
    (signal) => kitaplariGetir({ kategori: kitap.kategori, sayfa: 1 }, signal),
    [kitap.kategori],
  );
  if (durum.tur !== 'basarili') return null;

  const benzerler = durum.veri.filter((k) => k.id !== kitap.id).slice(0, BENZER_SAYISI);
  if (benzerler.length === 0) return null;

  return (
    <section className="benzer-kitaplar">
      <h3>Bu türden başka kitaplar</h3>
      <div className="kitap-listesi">
        {benzerler.map((k) => (
          <KitapKarti key={k.id} kitap={k} />
        ))}
      </div>
    </section>
  );
}
