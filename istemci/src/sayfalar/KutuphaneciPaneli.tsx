import { useRef, useState, type KeyboardEvent } from 'react';
import { Link, useSearchParams } from 'react-router';
import { useVeri, type VeriDurumu } from '../hooks/useVeri.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { iadeAl, odunclerGetir } from '../api/oduncler.ts';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';
import { oduncDurumu, tarihGoster } from '../tarih.ts';
import { oduncAramayaUyar } from '../arama.ts';
import type { Odunc } from '../tipler.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { KitapKapagi } from '../bilesenler/KitapKapagi.tsx';
import { OduncVerFormu } from '../bilesenler/OduncVerFormu.tsx';
import { IadeFormu } from '../bilesenler/IadeFormu.tsx';
import { iadeSonucuKarti, SonucKarti, type IslemSonucu } from '../bilesenler/SonucKarti.tsx';
import { PanelKitaplari } from '../bilesenler/PanelKitaplari.tsx';
import { PanelTakip } from '../bilesenler/PanelTakip.tsx';
import { PanelYakinda } from '../bilesenler/PanelYakinda.tsx';
import { SifreYenileFormu } from '../bilesenler/SifreYenileFormu.tsx';

// Sekmeler: adres çubuğundaki ?sekme= değeri. İlki varsayılan (adreste sekme yoksa ya da
// bilinmeyen bir değer varsa "Ödünç ve iade" açılır).
const SEKMELER = [
  { kod: 'odunc', ad: 'Ödünç ve iade' },
  { kod: 'takip', ad: 'Takip' },
  { kod: 'kitaplar', ad: 'Kitaplar' },
  { kod: 'yakinda', ad: 'Yakında gelecekler' },
  { kod: 'sifre', ad: 'Öğrenci şifresi' },
] as const;

type SekmeKodu = (typeof SEKMELER)[number]['kod'];

function sekmeOku(deger: string | null): SekmeKodu {
  return SEKMELER.find((s) => s.kod === deger)?.kod ?? 'odunc';
}

// Durum etiketinin rengi (yazı her zaman var; Hesabım'daki ödünç kartıyla aynı)
const DURUM_ROZETI = { gecikmis: 'rozet-gecikmis', songun: 'rozet-songun', kalan: 'rozet-suresinde' } as const;

// '/kutuphaneci' rotası (KorumaliRota rolGerekli="kutuphaneci").
// Üstte yeşil şerit (Ödünçte / Gecikmiş sayıları), altında beş sekme. Ödünç listeleri
// sayfada bir kez çekilir (şerit her sekmede görünür); bir ödünç/iade başarılı olunca
// yenilemeSayaci artar, iki liste yeniden çekilir (ders kalıbı).
export function KutuphaneciPaneli() {
  const { token, oturumSuresiDoldu } = useOturum();
  const [aramaParametreleri, setAramaParametreleri] = useSearchParams();
  const sekme = sekmeOku(aramaParametreleri.get('sekme'));
  const [yenilemeSayaci, setYenilemeSayaci] = useState(0);
  const sekmeDugmeleri = useRef<(HTMLButtonElement | null)[]>([]);

  function listeleriYenile() {
    setYenilemeSayaci((n) => n + 1);
  }

  async function oturumluCagri<T>(cagri: Promise<T>): Promise<T> {
    try {
      return await cagri;
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        oturumSuresiDoldu();
      }
      throw e;
    }
  }

  // Gecikmişler sunucudan ayrı istenir (GET /oduncler?gecikmis=true, ödev Z8)
  const gecikmisler = useVeri<Odunc[]>(
    (signal) => oturumluCagri(odunclerGetir(true, token, signal)),
    [token, yenilemeSayaci],
  );
  const tumOduncler = useVeri<Odunc[]>(
    (signal) => oturumluCagri(odunclerGetir(false, token, signal)),
    [token, yenilemeSayaci],
  );

  // Sekme değişince adres değişir (?sekme=kitaplar): yenileyince aynı sekme açılır,
  // tarayıcının geri düğmesi önceki sekmeye döner (katalogdaki kategori gibi tarih kaydına eklenir).
  function sekmeSec(kod: SekmeKodu) {
    if (kod === sekme) return; // tarih kaydı değişmesin
    setAramaParametreleri(kod === 'odunc' ? {} : { sekme: kod });
  }

  // Klavye (WAI-ARIA sekme kalıbı): sol/sağ ok önceki/sonraki sekme, Home/End ilk/son.
  // Sekme hemen seçilir ve odak ona geçer; Tab tuşu sekme listesinden içeriğe iner.
  function sekmeTusu(e: KeyboardEvent<HTMLButtonElement>, sira: number) {
    let yeni = sira;
    if (e.key === 'ArrowRight') yeni = (sira + 1) % SEKMELER.length;
    else if (e.key === 'ArrowLeft') yeni = (sira - 1 + SEKMELER.length) % SEKMELER.length;
    else if (e.key === 'Home') yeni = 0;
    else if (e.key === 'End') yeni = SEKMELER.length - 1;
    else return;
    e.preventDefault();
    sekmeSec(SEKMELER[yeni].kod);
    sekmeDugmeleri.current[yeni]?.focus();
  }

  const aktifSayisi =
    tumOduncler.tur === 'basarili' ? String(tumOduncler.veri.filter((o) => o.durum === 'aktif').length) : '–';
  const gecikmisSayisi = gecikmisler.tur === 'basarili' ? String(gecikmisler.veri.length) : '–';

  return (
    <section className="bolum panel">
      <div className="panel-serit">
        <h2>Kütüphaneci Paneli</h2>
        <dl className="panel-sayilar">
          <div>
            <dt>Ödünçte</dt>
            <dd>{aktifSayisi}</dd>
          </div>
          <div>
            <dt>Gecikmiş</dt>
            <dd>{gecikmisSayisi}</dd>
          </div>
        </dl>
      </div>

      <div className="panel-sekmeler" role="tablist" aria-label="Panel bölümleri">
        {SEKMELER.map((s, sira) => (
          <button
            key={s.kod}
            ref={(dugme) => {
              sekmeDugmeleri.current[sira] = dugme;
            }}
            type="button"
            role="tab"
            id={`sekme-${s.kod}`}
            aria-selected={sekme === s.kod}
            aria-controls={`sekme-paneli-${s.kod}`}
            tabIndex={sekme === s.kod ? 0 : -1}
            onClick={() => sekmeSec(s.kod)}
            onKeyDown={(e) => sekmeTusu(e, sira)}
          >
            {s.ad}
          </button>
        ))}
      </div>

      {/* Yalnız seçili sekmenin içeriği çizilir; ekran okuyucu "sekme paneli" olarak duyurur */}
      <div role="tabpanel" id={`sekme-paneli-${sekme}`} aria-labelledby={`sekme-${sekme}`} tabIndex={0} className="panel-sekme-paneli">
        {sekme === 'odunc' && (
          <OduncIadeSekmesi gecikmisler={gecikmisler} tumOduncler={tumOduncler} onDegisti={listeleriYenile} />
        )}
        {sekme === 'takip' && <PanelTakip tumOduncler={tumOduncler} />}
        {sekme === 'kitaplar' && <PanelKitaplari />}
        {sekme === 'yakinda' && <PanelYakinda />}
        {sekme === 'sifre' && (
          <section className="kart sifre-sekmesi">
            <h3>Öğrenci şifresi</h3>
            <p className="panel-uyari">Önce öğrencinin kimliğine bak. Eski şifresi hemen geçersiz olur.</p>
            <p className="satir-alt">Şifresini unutan öğrenci kimliğiyle gelir; numarasını yaz, geçici şifreyi ona söyle.</p>
            <SifreYenileFormu />
          </section>
        )}
      </div>
    </section>
  );
}

interface OduncIadeSekmesiProps {
  gecikmisler: VeriDurumu<Odunc[]>;
  tumOduncler: VeriDurumu<Odunc[]>;
  onDegisti: () => void;
}

// "Ödünç ve iade" sekmesi: iki form yan yana, altında ortak sonuç kartı ve ödünçteki kitaplar.
function OduncIadeSekmesi({ gecikmisler, tumOduncler, onDegisti }: OduncIadeSekmesiProps) {
  const { token, oturumSuresiDoldu } = useOturum();
  const [sonuc, setSonuc] = useState<IslemSonucu | null>(null); // yeniden çekmede kaybolmaz
  const [iadeSuruyor, setIadeSuruyor] = useState(false);
  const [arama, setArama] = useState(''); // iade alınınca ve liste yenilenince silinmez
  const aramaKutusu = useRef<HTMLInputElement>(null);

  // Listedeki "İade al" düğmesi (geri alınamaz: onay sorulur)
  async function satirdanIadeAl(odunc: Odunc) {
    if (iadeSuruyor) return; // çift istek gitmesin
    if (!window.confirm(`${odunc.kitapBaslik} (${odunc.barkod}), ${odunc.kullaniciAdi}: iade alınsın mı?`)) {
      return;
    }
    setIadeSuruyor(true);
    setSonuc(null);
    try {
      setSonuc(iadeSonucuKarti(await iadeAl(odunc.id, token)));
      onDegisti();
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        oturumSuresiDoldu();
        return;
      }
      // Ör. 409 "Bu ödünç zaten iade edilmiş" (başka sekmede alınmış): mesaj + güncel liste
      setSonuc({ tur: 'hata', metin: hataMetni(e) });
      onDegisti();
    } finally {
      setIadeSuruyor(false);
    }
  }

  // İki başlık (ödev Z8 "gecikmiş ödünçler listesi"):
  // - "Gecikmiş ödünçler": sunucunun gecikmiş listesi (GET /oduncler?gecikmis=true).
  // - "Diğer ödünçler": aktif ödünçlerden gecikmiş listesinde OLMAYANLAR (aynı ödünç iki yerde görünmez).
  // Diğerleri iki liste de gelince hesaplanır; yoksa gecikmiş bir ödünç bir an "diğer"de görünürdü.
  // Arama iki listeyi de süzer; ikisi de son iade tarihi en eski olan üstte.
  // Şeritteki ve başlıktaki gecikmiş sayısı süzülmemiş listeden gelir.
  const aramaVar = arama.trim() !== '';
  const sirala = (a: Odunc, b: Odunc) => a.sonIadeTarihi.localeCompare(b.sonIadeTarihi);
  const gecikmisListe = gecikmisler.tur === 'basarili' ? gecikmisler.veri : null;
  const gecikmisKimlikleri = new Set((gecikmisListe ?? []).map((odunc) => odunc.id));
  const gorunenGecikmisler = gecikmisListe
    ? gecikmisListe.filter((odunc) => oduncAramayaUyar(odunc, arama)).sort(sirala)
    : [];
  const gorunenDigerleri =
    gecikmisListe && tumOduncler.tur === 'basarili'
      ? tumOduncler.veri
          .filter((odunc) => odunc.durum === 'aktif' && !gecikmisKimlikleri.has(odunc.id))
          .filter((odunc) => oduncAramayaUyar(odunc, arama))
          .sort(sirala)
      : [];
  const ikisiYuklendi = gecikmisListe !== null && tumOduncler.tur === 'basarili';
  const sonucSayisi = gorunenGecikmisler.length + gorunenDigerleri.length;

  function aramayiTemizle() {
    setArama('');
    aramaKutusu.current?.focus();
  }

  return (
    <>
      <div className="panel-izgara">
        <section className="kart">
          <h3>Ödünç ver</h3>
          <OduncVerFormu onBasla={() => setSonuc(null)} onSonuc={setSonuc} onDegisti={onDegisti} />
        </section>
        <section className="kart">
          <h3>İade al</h3>
          <IadeFormu onBasla={() => setSonuc(null)} onSonuc={setSonuc} onDegisti={onDegisti} />
        </section>
      </div>

      {sonuc && <SonucKarti sonuc={sonuc} />}

      <section className="panel-odunc-listesi">
        <div className="panel-liste-ust">
          <h3>Ödünçteki kitaplar</h3>
        </div>
        <div className="panel-arama">
          <label htmlFor="odunc-arama">Ödünçlerde ara</label>
          <input
            id="odunc-arama"
            ref={aramaKutusu}
            type="search"
            autoComplete="off"
            aria-describedby="odunc-arama-ipucu"
            value={arama}
            onChange={(e) => setArama(e.target.value)}
          />
          <span id="odunc-arama-ipucu" className="alan-ipucu">
            Kitap adı, barkod, öğrenci numarası ya da üye no
          </span>
          {/* Hep yerinde duran canlı bölge: içerik değişince ekran okuyucu "2 sonuç" der.
              Yalnız arama yazılıyken ve liste yüklüyken dolu. */}
          <p className="panel-arama-sonuc" role="status">
            {aramaVar && ikisiYuklendi ? `${sonucSayisi} sonuç` : ''}
          </p>
          {aramaVar && ikisiYuklendi && sonucSayisi === 0 && (
            <div className="panel-bos">
              <p>Aramana uyan ödünç yok.</p>
              <button type="button" className="ikincil-dugme" onClick={aramayiTemizle}>
                Aramayı temizle
              </button>
            </div>
          )}
        </div>

        {/* Önce gecikmişler: kütüphanecinin ilk görmesi gereken liste (ödev Z8) */}
        <section className="panel-odunc-grubu" aria-labelledby="gecikmis-baslik">
          <h4 id="gecikmis-baslik" className="panel-grup-baslik takip-gecikmis">
            Gecikmiş ödünçler
            {gecikmisListe && <span className="panel-grup-sayi"> ({gecikmisListe.length})</span>}
          </h4>
          {gecikmisler.tur === 'yukleniyor' && <Yukleniyor />}
          {gecikmisler.tur === 'hata' && <HataMesaji mesaj={gecikmisler.mesaj} />}
          {gecikmisListe && (
            <OduncListesi
              oduncler={gorunenGecikmisler}
              bosMesaj={aramaVar ? 'Aramana uyan gecikmiş ödünç yok.' : 'Gecikmiş ödünç yok.'}
              iadeSuruyor={iadeSuruyor}
              onIade={satirdanIadeAl}
            />
          )}
        </section>

        <section className="panel-odunc-grubu" aria-labelledby="diger-baslik">
          <h4 id="diger-baslik" className="panel-grup-baslik">
            Diğer ödünçler
            {ikisiYuklendi && !aramaVar && <span className="panel-grup-sayi"> ({gorunenDigerleri.length})</span>}
          </h4>
          {(gecikmisler.tur === 'yukleniyor' || tumOduncler.tur === 'yukleniyor') && <Yukleniyor />}
          {/* Aynı hata iki kez görünmesin (ör. sunucu kapalı): gecikmişlerde gösterildiyse burada yok */}
          {tumOduncler.tur === 'hata' && gecikmisler.tur !== 'hata' && <HataMesaji mesaj={tumOduncler.mesaj} />}
          {ikisiYuklendi && (
            <OduncListesi
              oduncler={gorunenDigerleri}
              bosMesaj={aramaVar ? 'Aramana uyan başka ödünç yok.' : 'Başka ödünçte kitap yok.'}
              iadeSuruyor={iadeSuruyor}
              onIade={satirdanIadeAl}
            />
          )}
        </section>
      </section>
    </>
  );
}

interface OduncListesiProps {
  oduncler: Odunc[];
  bosMesaj: string;
  iadeSuruyor: boolean;
  onIade: (odunc: Odunc) => void;
}

// Satır: kapak, kitap adı (kitap sayfasına) + barkod, öğrenci no + üye no, durum etiketi
// ("7 gün gecikti" / "Bugün son gün" / "10 gün kaldı") + son iade, "İade al".
function OduncListesi({ oduncler, bosMesaj, iadeSuruyor, onIade }: OduncListesiProps) {
  if (oduncler.length === 0) {
    return <p className="panel-bos">{bosMesaj}</p>;
  }
  return (
    <ul className="panel-liste">
      {oduncler.map((odunc) => {
        const durum = oduncDurumu(odunc);
        return (
          <li key={odunc.id} className={durum.tur === 'gecikmis' ? 'panel-satir gecikmis-satir' : 'panel-satir'}>
            <div className="panel-satir-kapak kapak-44">
              <KitapKapagi kitap={{ id: odunc.kitapId, baslik: odunc.kitapBaslik }} yazisiz />
            </div>
            <div className="panel-satir-ana">
              <Link to={`/kitaplar/${odunc.kitapId}`} className="panel-satir-baslik">
                {odunc.kitapBaslik}
              </Link>
              <span className="panel-satir-alt">Barkod {odunc.barkod}</span>
            </div>
            <div className="panel-satir-kisi">
              {/* Öğrenci numarası (kullanıcı adı) + ödünç formuna yazılan üye numarası */}
              <strong>{odunc.kullaniciAdi}</strong>
              <span className="panel-satir-alt">Üye no {odunc.kullaniciId}</span>
            </div>
            <div className="panel-satir-durum">
              <span className={`rozet ${DURUM_ROZETI[durum.tur]}`}>{durum.metin}</span>
              <span className="panel-satir-alt">Son iade {tarihGoster(odunc.sonIadeTarihi)}</span>
            </div>
            <div className="panel-satir-dugmeler">
              <button type="button" className="ikincil-dugme" disabled={iadeSuruyor} onClick={() => onIade(odunc)}>
                İade al
                <span className="ekran-okuyucu">: {odunc.kitapBaslik}</span>
              </button>
            </div>
          </li>
        );
      })}
    </ul>
  );
}
