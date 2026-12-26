import { useState } from 'react';
import { Link } from 'react-router';
import { useVeri } from '../hooks/useVeri.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { profilEksikMi, useProfil } from '../hooks/useProfil.ts';
import { okurLigiGetir, okurLigiKatilim } from '../api/okurLigi.ts';
import { profilGetir } from '../api/profil.ts';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';
import type { OkurLigi, OkurLigiSatiri } from '../tipler.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';

// Podyum soldan sağa 2-1-3 dizilir; ekran okuyucu için liste yine 1-2-3 sırasındadır
// (görsel sıra CSS `order` ile, bkz. .podyum-1/2/3).
const PODYUM_SIRALARI = [1, 2, 3];

// '/okur-ligi' (yalnız öğrenci). Sıralama sunucuda hesaplanır; burada yalnız gösterilir.
// Katıl/çık sonrası lig yeniden çekilir; mesaj ayrı state'te, yeniden çekmede kaybolmaz.
export function OkurLigiSayfasi() {
  const { token, oturumSuresiDoldu } = useOturum();
  const { profilDurumu, profilGuncellendi } = useProfil();
  const [yenile, setYenile] = useState(0);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);

  const lig = useVeri<OkurLigi>(async (signal) => {
    try {
      return await okurLigiGetir(token, signal);
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) oturumSuresiDoldu();
      throw e;
    }
  }, [token, yenile]);

  async function katilimDegistir(katiliyor: boolean) {
    if (gonderiliyor) return;
    setGonderiliyor(true);
    setHata(null);
    try {
      await okurLigiKatilim(katiliyor, token);
      setYenile((n) => n + 1);
      // Öğrenci kartındaki "Ayın Okuru" rozeti katılıma bağlı: profil de tazelenir.
      profilGuncellendi(await profilGetir(token));
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        oturumSuresiDoldu();
        return;
      }
      setHata(hataMetni(e)); // ör. 409 "Önce Profilim'deki bilgilerini tamamla."
    } finally {
      setGonderiliyor(false);
    }
  }

  if (lig.tur === 'yukleniyor') return <Yukleniyor />;
  if (lig.tur === 'hata') {
    return (
      <section className="bolum">
        <h2>Okur Ligi</h2>
        <HataMesaji mesaj={lig.mesaj} />
        <Link to="/" className="geri-baglanti">
          ‹ Kataloğa dön
        </Link>
      </section>
    );
  }
  const veri = lig.veri;
  const ilkUc = veri.siralama.slice(0, 3);
  const digerleri = veri.siralama.slice(3);
  const benim = veri.siralama.find((satir) => satir.benim) ?? veri.benimSatirim;

  return (
    <section className="bolum okur-ligi">
      <section className="lig-ust oturum-lacivert desen-halka">
        <h2>Okur Ligi</h2>
        <p>{veri.ay} ayının en çok okuyanları</p>
        <p className="lig-kalan">
          {veri.kalanGun === 0 ? 'Bugün ayın son günü' : `Ayın bitmesine ${veri.kalanGun} gün var`}
        </p>
      </section>

      <div className="lig-duzen">
        <div className="lig-ana">
          <div className="kart">
            <h3>Bu ayın sıralaması</h3>
            {veri.siralama.length === 0 ? (
              <p>Bu ay henüz kimse sıralamada değil.</p>
            ) : (
              <>
                <ol className="podyum">
                  {PODYUM_SIRALARI.map((sira) => (
                    <PodyumYeri key={sira} sira={sira} satir={ilkUc[sira - 1]} />
                  ))}
                </ol>
                {digerleri.length > 0 && (
                  <ol className="lig-listesi" start={4}>
                    {digerleri.map((satir) => (
                      <LigSatiri key={satir.sira} satir={satir} />
                    ))}
                  </ol>
                )}
                {veri.benimSatirim && (
                  <ol className="lig-listesi lig-listesi-ben" start={veri.benimSatirim.sira}>
                    <LigSatiri satir={veri.benimSatirim} />
                  </ol>
                )}
              </>
            )}
          </div>

          <div className="kart lig-durum">
            {veri.katiliyorum ? (
              <>
                <p className="lig-durum-cumle" role="status">
                  {durumCumlesi(benim, veri.ilk3IcinGereken)}
                </p>
                <button
                  type="button"
                  className="baglanti-dugme"
                  disabled={gonderiliyor}
                  onClick={() => katilimDegistir(false)}
                >
                  Sıralamadan çık
                </button>
              </>
            ) : profilEksikMi(profilDurumu) || veri.gorunenAdim === null ? (
              <p>
                Sıralamaya katılmak için önce <Link to="/profil">Profilim'deki bilgilerini tamamla</Link>.
              </p>
            ) : (
              <>
                <p>Sıralamada görünmüyorsun. Katılırsan bu ay okuduğun kitap sayısı listede görünür.</p>
                <button type="button" disabled={gonderiliyor} onClick={() => katilimDegistir(true)}>
                  {gonderiliyor ? 'Katılıyor…' : 'Sıralamaya katıl'}
                </button>
                <p className="satir-alt">Adın “{veri.gorunenAdim}” olarak görünür.</p>
              </>
            )}
            {hata && <p className="hata" role="alert">{hata}</p>}
          </div>
        </div>

        <aside className="lig-yan">
          <div className="kart">
            <h3>Ayın ödülü</h3>
            <p>
              Ay bitince ilk 3'e giren öğrencilerin kartında bir ay boyunca <strong>“Ayın Okuru”</strong> rozeti
              görünür.
            </p>
          </div>
          <div className="kart">
            <h3>
              {veri.gecenAy.ay} ayının okurları
            </h3>
            {veri.gecenAy.ilkUc.length === 0 ? (
              <p>Geçen ay sıralamada kimse yoktu.</p>
            ) : (
              <ol className="lig-listesi lig-gecen-ay">
                {veri.gecenAy.ilkUc.map((satir) => (
                  <LigSatiri key={satir.sira} satir={satir} />
                ))}
              </ol>
            )}
          </div>
          <div className="kart">
            <h3>Nasıl sayılır?</h3>
            <ul className="lig-kurallar">
              <li>O ay aldığın her farklı kitap 1 sayılır.</li>
              <li>Aynı gün geri verilen kitap sayılmaz.</li>
              <li>Eşitlikte sayıya önce ulaşan öndedir.</li>
            </ul>
          </div>
        </aside>
      </div>
    </section>
  );
}

// "5. sıradasın. İlk 3 için 3 kitap daha oku." / "İlk 3'tesin!"
function durumCumlesi(benim: OkurLigiSatiri | null | undefined, gereken: number | null): string {
  if (benim && benim.sira <= 3) return `${benim.sira}. sıradasın. İlk 3'tesin!`;
  // Katılmış ama profili sonradan boşalmış: sunucu onu saymaz (gereken null).
  if (gereken === null) return "Profilim'deki bilgilerin eksik olduğu için sıralamada görünmüyorsun.";
  if (benim) return `${benim.sira}. sıradasın. İlk 3 için ${gereken} kitap daha oku.`;
  return `Bu ay henüz sayılan kitabın yok. İlk 3 için ${gereken} kitap oku.`;
}

function PodyumYeri({ sira, satir }: { sira: number; satir: OkurLigiSatiri | undefined }) {
  return (
    <li className={`podyum-yeri podyum-${sira}${satir?.benim ? ' benim' : ''}`}>
      <span className="podyum-ad">
        {satir ? satir.ad : '—'}
        {satir?.benim && ' (sen)'}
      </span>
      <span className="podyum-sayi">{satir ? `${satir.kitapSayisi} kitap` : 'Boş'}</span>
      <span className="podyum-blok" aria-hidden="true">
        {sira}
      </span>
      <span className="ekran-okuyucu">{sira}. sıra</span>
    </li>
  );
}

function LigSatiri({ satir }: { satir: OkurLigiSatiri }) {
  return (
    <li className={satir.benim ? 'benim' : undefined}>
      <span className="lig-sira" aria-hidden="true">
        {satir.sira}
      </span>
      <span className="lig-ad">
        {satir.ad}
        {satir.benim && ' (sen)'}
      </span>
      <span className="lig-sayi">{satir.kitapSayisi} kitap</span>
    </li>
  );
}
