import { useState } from 'react';
import { Link } from 'react-router';
import { useVeri } from '../hooks/useVeri.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { iadeAl, odunclerGetir } from '../api/oduncler.ts';
import { kitapEkle, type KitapOlusturGirdisi } from '../api/kitaplar.ts';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';
import { gecikmisMi, tarihGoster } from '../tarih.ts';
import type { Kitap, Odunc } from '../tipler.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { OduncVerFormu } from '../bilesenler/OduncVerFormu.tsx';
import { IadeFormu } from '../bilesenler/IadeFormu.tsx';
import { BOS_KITAP_FORMU, KitapFormu } from '../bilesenler/KitapFormu.tsx';
import { SifreYenileFormu } from '../bilesenler/SifreYenileFormu.tsx';

interface Mesaj {
  tur: 'basari' | 'hata';
  metin: string;
}

// '/kutuphaneci' rotası (KorumaliRota rolGerekli="kutuphaneci").
// Bölümler: 1 Ödünç ver, 2 İade al, 3 Ödünç listeleri (gecikmiş + aktif), 4 Yeni kitap ekle,
// 5 Şifre yenile (öğrenciye geçici şifre).
// Bir ödünç/iade başarılı olunca yenilemeSayaci artar, iki liste yeniden çekilir (ders kalıbı).
export function KutuphaneciPaneli() {
  const { token, oturumSuresiDoldu } = useOturum();
  const [yenilemeSayaci, setYenilemeSayaci] = useState(0);
  const [listeMesaji, setListeMesaji] = useState<Mesaj | null>(null); // yeniden çekmede kaybolmaz
  const [iadeSuruyor, setIadeSuruyor] = useState(false);
  const [eklenenKitap, setEklenenKitap] = useState<Kitap | null>(null);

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

  const gecikmisler = useVeri<Odunc[]>(
    (signal) => oturumluCagri(odunclerGetir(true, token, signal)),
    [token, yenilemeSayaci],
  );
  const tumOduncler = useVeri<Odunc[]>(
    (signal) => oturumluCagri(odunclerGetir(false, token, signal)),
    [token, yenilemeSayaci],
  );

  // Tablodaki "İade al" düğmesi
  async function satirdanIadeAl(odunc: Odunc) {
    if (iadeSuruyor) return; // çift istek gitmesin
    if (!window.confirm(`${odunc.kitapBaslik} (${odunc.barkod}), ${odunc.kullaniciAdi}: iade alınsın mı?`)) {
      return;
    }
    setIadeSuruyor(true);
    setListeMesaji(null);
    try {
      await iadeAl(odunc.id, token);
      setListeMesaji({ tur: 'basari', metin: `${odunc.kitapBaslik} (${odunc.barkod}) iade alındı, nüsha rafta.` });
      listeleriYenile();
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        oturumSuresiDoldu();
        return;
      }
      // Ör. 409 "Bu ödünç zaten iade edilmiş" (başka sekmede alınmış): mesaj + güncel liste
      setListeMesaji({ tur: 'hata', metin: hataMetni(e) });
      listeleriYenile();
    } finally {
      setIadeSuruyor(false);
    }
  }

  async function yeniKitapKaydet(girdi: KitapOlusturGirdisi) {
    setEklenenKitap(null);
    const kitap = await kitapEkle(girdi, token); // hata fırlatırsa KitapFormu gösterir
    setEklenenKitap(kitap);
  }

  return (
    <section className="bolum panel">
      <h2>Kütüphaneci Paneli</h2>

      {/* Her bölüm beyaz bir kart; geniş ekranda 1 ve 2 yan yana (panel-izgara) */}
      <div className="panel-izgara">
        <section className="kart">
          <h3>1. Ödünç ver</h3>
          <OduncVerFormu onDegisti={listeleriYenile} />
        </section>

        <section className="kart">
          <h3>2. İade al</h3>
          <IadeFormu onDegisti={listeleriYenile} />
        </section>
      </div>

      <section className="kart">
        <h3>3. Ödünç listeleri</h3>
        {listeMesaji && (
          <p
            className={listeMesaji.tur === 'basari' ? 'bilgi' : 'sayfa-hata'}
            role={listeMesaji.tur === 'basari' ? 'status' : 'alert'}
          >
            {listeMesaji.metin}
          </p>
        )}

        <h4>Gecikmiş ödünçler</h4>
        {gecikmisler.tur === 'yukleniyor' && <Yukleniyor />}
        {gecikmisler.tur === 'hata' && <HataMesaji mesaj={gecikmisler.mesaj} />}
        {gecikmisler.tur === 'basarili' && (
          <OduncTablosu
            oduncler={gecikmisler.veri}
            bosMesaj="Gecikmiş ödünç yok."
            iadeSuruyor={iadeSuruyor}
            onIade={satirdanIadeAl}
          />
        )}

        <h4>Aktif ödünçler</h4>
        {tumOduncler.tur === 'yukleniyor' && <Yukleniyor />}
        {tumOduncler.tur === 'hata' && <HataMesaji mesaj={tumOduncler.mesaj} />}
        {tumOduncler.tur === 'basarili' && (
          <OduncTablosu
            // Aktifler son iade tarihine göre (en yakın üstte; gecikmişler kendiliğinden en üstte)
            oduncler={tumOduncler.veri
              .filter((odunc) => odunc.durum === 'aktif')
              .sort((a, b) => a.sonIadeTarihi.localeCompare(b.sonIadeTarihi))}
            bosMesaj="Aktif ödünç yok."
            iadeSuruyor={iadeSuruyor}
            onIade={satirdanIadeAl}
          />
        )}
      </section>

      <section className="kart">
        <h3>4. Yeni kitap ekle</h3>
        {eklenenKitap && (
          <p className="bilgi" role="status">
            "{eklenenKitap.baslik}" eklendi.{' '}
            <Link to={`/kitaplar/${eklenenKitap.id}`}>Kitap sayfasına git (nüsha ekleyin)</Link>
          </p>
        )}
        <KitapFormu baslangic={BOS_KITAP_FORMU} dugmeMetni="Kitabı ekle" onKaydet={yeniKitapKaydet} />
      </section>

      <section className="kart">
        <h3>5. Şifre yenile</h3>
        <p className="satir-alt">Şifresini unutan öğrenci kimliğiyle gelir; numarasını yaz, geçici şifreyi ona söyle.</p>
        <SifreYenileFormu />
      </section>
    </section>
  );
}

interface OduncTablosuProps {
  oduncler: Odunc[];
  bosMesaj: string;
  iadeSuruyor: boolean;
  onIade: (odunc: Odunc) => void;
}

// Gecikmiş satır: CSS sınıfı (kırmızı) + "Gecikmiş" yazısı; renk tek başına değil.
function OduncTablosu({ oduncler, bosMesaj, iadeSuruyor, onIade }: OduncTablosuProps) {
  if (oduncler.length === 0) {
    return <p>{bosMesaj}</p>;
  }
  return (
    <div className="tablo-kaydirma">
      <table className="liste-tablosu">
        <thead>
          <tr>
            <th scope="col">Kitap</th>
            <th scope="col">Barkod</th>
            <th scope="col">Üye</th>
            <th scope="col">Alış</th>
            <th scope="col">Son iade</th>
            <th scope="col">Durum</th>
            <th scope="col">İşlem</th>
          </tr>
        </thead>
        <tbody>
          {oduncler.map((odunc) => (
            <tr key={odunc.id} className={gecikmisMi(odunc) ? 'gecikmis' : undefined}>
              <td>{odunc.kitapBaslik}</td>
              <td>{odunc.barkod}</td>
              <td>
                {/* Öğrenci numarası (öğrencinin kullanıcı adı) + ödünç formuna yazılan üye numarası */}
                {odunc.kullaniciAdi} (üye no: {odunc.kullaniciId})
              </td>
              <td>{tarihGoster(odunc.alisTarihi)}</td>
              <td>{tarihGoster(odunc.sonIadeTarihi)}</td>
              <td>
                {gecikmisMi(odunc) ? (
                  <span className="rozet rozet-gecikmis">Gecikmiş</span>
                ) : (
                  <span className="rozet rozet-suresinde">Süresi içinde</span>
                )}
              </td>
              <td>
                <button type="button" disabled={iadeSuruyor} onClick={() => onIade(odunc)}>
                  İade al
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
