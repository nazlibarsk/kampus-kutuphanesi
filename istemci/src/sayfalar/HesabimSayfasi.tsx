import { useState } from 'react';
import { Link } from 'react-router';
import { useVeri } from '../hooks/useVeri.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { benimOdunclerimiGetir } from '../api/oduncler.ts';
import { benimRezervasyonlarimiGetir, rezervasyonIptal } from '../api/rezervasyonlar.ts';
import { ApiHatasi } from '../api/istemci.ts';
import { gecikmisMi, tarihGoster } from '../tarih.ts';
import type { Odunc, Rezervasyon, RezervasyonDurumu } from '../tipler.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';

const REZERVASYON_ETIKETI: Record<RezervasyonDurumu, string> = {
  bekliyor: 'Bekliyor',
  hazir: 'Hazır',
  iptal: 'İptal edildi',
  tamamlandi: 'Tamamlandı',
};

function aktifRezervasyonMu(rezervasyon: Rezervasyon): boolean {
  return rezervasyon.durum === 'bekliyor' || rezervasyon.durum === 'hazir';
}

interface Mesaj {
  tur: 'basari' | 'hata';
  metin: string;
}

// '/hesabim' rotası (KorumaliRota içinde). Ödünçler ve rezervasyonlar AYRI isteklerle
// çekilir (ödev §1.7 Adım 5); her bölüm kendi yükleniyor/hata durumunu gösterir.
// Herhangi bir istek 401 alırsa (token süresi dolmuş) çıkış yapılır; KorumaliRota
// /giris'e yönlendirir ve orada "Oturumunuzun süresi doldu" yazar (ders §10.4.4).
export function HesabimSayfasi() {
  const { kullanici, token, oturumSuresiDoldu } = useOturum();
  const [rezervasyonYenile, setRezervasyonYenile] = useState(0); // artınca liste yeniden çekilir
  const [mesaj, setMesaj] = useState<Mesaj | null>(null); // yeniden çekmede kaybolmaz
  const [iptalSuruyor, setIptalSuruyor] = useState(false);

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

  const oduncler = useVeri<Odunc[]>(
    (signal) => oturumluCagri(benimOdunclerimiGetir(token, signal)),
    [token],
  );
  const rezervasyonlar = useVeri<Rezervasyon[]>(
    (signal) => oturumluCagri(benimRezervasyonlarimiGetir(token, signal)),
    [token, rezervasyonYenile],
  );

  async function iptalEt(rezervasyon: Rezervasyon) {
    if (iptalSuruyor) return; // çift istek gitmesin
    if (!window.confirm(`"${rezervasyon.kitapBaslik}" rezervasyonunu iptal etmek istiyor musunuz?`)) {
      return;
    }
    setIptalSuruyor(true);
    setMesaj(null);
    try {
      await rezervasyonIptal(rezervasyon.id, token);
      setMesaj({ tur: 'basari', metin: 'Rezervasyon iptal edildi.' });
      setRezervasyonYenile((n) => n + 1);
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        oturumSuresiDoldu();
      } else if (e instanceof ApiHatasi && e.status === 409) {
        // Ör. başka bir sekmede zaten iptal edilmiş: mesaj + güncel liste.
        setMesaj({ tur: 'hata', metin: typeof e.detail === 'string' ? e.detail : 'İptal edilemedi.' });
        setRezervasyonYenile((n) => n + 1);
      } else if (e instanceof ApiHatasi && typeof e.detail === 'string') {
        setMesaj({ tur: 'hata', metin: e.detail });
      } else {
        setMesaj({ tur: 'hata', metin: e instanceof Error ? e.message : 'Beklenmeyen bir hata oluştu.' });
      }
    } finally {
      setIptalSuruyor(false);
    }
  }

  return (
    <section className="bolum">
      <h2>Hesabım</h2>
      {kullanici?.rol === 'uye' && (
        <p>
          Üye numaranız: <strong>{kullanici.id}</strong>. Ödünç alırken kütüphaneciye bu numarayı söyleyin.
        </p>
      )}

      <section className="kart">
        <h3>Ödünçlerim</h3>
        {oduncler.tur === 'yukleniyor' && <Yukleniyor />}
        {oduncler.tur === 'hata' && <HataMesaji mesaj={oduncler.mesaj} />}
        {oduncler.tur === 'basarili' && <OduncTablolari oduncler={oduncler.veri} />}
      </section>

      <section className="kart">
        <h3>Rezervasyonlarım</h3>
        {mesaj && (
          <p
            className={mesaj.tur === 'basari' ? 'bilgi' : 'sayfa-hata'}
            role={mesaj.tur === 'basari' ? 'status' : 'alert'}
          >
            {mesaj.metin}
          </p>
        )}
        {rezervasyonlar.tur === 'yukleniyor' && <Yukleniyor />}
        {rezervasyonlar.tur === 'hata' && <HataMesaji mesaj={rezervasyonlar.mesaj} />}
        {rezervasyonlar.tur === 'basarili' &&
          (rezervasyonlar.veri.length === 0 ? (
            <p>Rezervasyonunuz yok.</p>
          ) : (
            <div className="tablo-kaydirma">
              <table className="liste-tablosu">
                <thead>
                  <tr>
                    <th scope="col">Kitap</th>
                    <th scope="col">Tarih</th>
                    <th scope="col">Durum</th>
                    <th scope="col">İşlem</th>
                  </tr>
                </thead>
                <tbody>
                  {rezervasyonlar.veri.map((rezervasyon) => (
                    <tr key={rezervasyon.id}>
                      <td>
                        <Link to={`/kitaplar/${rezervasyon.kitapId}`}>{rezervasyon.kitapBaslik}</Link>
                      </td>
                      <td>{tarihGoster(rezervasyon.olusturmaZamani)}</td>
                      <td>
                        <span className={`rozet rozet-${rezervasyon.durum}`}>
                          {REZERVASYON_ETIKETI[rezervasyon.durum]}
                        </span>
                      </td>
                      <td>
                        {aktifRezervasyonMu(rezervasyon) && (
                          <button type="button" disabled={iptalSuruyor} onClick={() => iptalEt(rezervasyon)}>
                            İptal et
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ))}
      </section>
    </section>
  );
}

interface OduncTablolariProps {
  oduncler: Odunc[];
}

// Aktif ödünçler son iade tarihine göre (en yakın üstte; ISO metinler zaman sırasıyla
// karşılaştırılabilir). filter yeni dizi döndürdüğü için sort state'i değiştirmez.
// Gecikmiş satır: CSS sınıfı (kırmızı) + "Gecikmiş" yazısı; renk tek başına değil.
function OduncTablolari({ oduncler }: OduncTablolariProps) {
  const aktifler = oduncler
    .filter((odunc) => odunc.durum === 'aktif')
    .sort((a, b) => a.sonIadeTarihi.localeCompare(b.sonIadeTarihi));
  const gecmis = oduncler.filter((odunc) => odunc.durum === 'iade_edildi');

  return (
    <>
      <h4>Aktif</h4>
      {aktifler.length === 0 ? (
        <p>Aktif ödüncünüz yok.</p>
      ) : (
        <div className="tablo-kaydirma">
          <table className="liste-tablosu">
            <thead>
              <tr>
                <th scope="col">Kitap</th>
                <th scope="col">Barkod</th>
                <th scope="col">Alış</th>
                <th scope="col">Son iade</th>
                <th scope="col">Durum</th>
              </tr>
            </thead>
            <tbody>
              {aktifler.map((odunc) => (
                <tr key={odunc.id} className={gecikmisMi(odunc) ? 'gecikmis' : undefined}>
                  <td>{odunc.kitapBaslik}</td>
                  <td>{odunc.barkod}</td>
                  <td>{tarihGoster(odunc.alisTarihi)}</td>
                  <td>{tarihGoster(odunc.sonIadeTarihi)}</td>
                  <td>
                    {gecikmisMi(odunc) ? (
                      <span className="rozet rozet-gecikmis">Gecikmiş</span>
                    ) : (
                      <span className="rozet rozet-suresinde">Süresi içinde</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <h4>Geçmiş</h4>
      {gecmis.length === 0 ? (
        <p>Henüz iade ettiğiniz bir ödünç yok.</p>
      ) : (
        <div className="tablo-kaydirma">
          <table className="liste-tablosu">
            <thead>
              <tr>
                <th scope="col">Kitap</th>
                <th scope="col">Barkod</th>
                <th scope="col">Alış</th>
                <th scope="col">İade</th>
              </tr>
            </thead>
            <tbody>
              {gecmis.map((odunc) => (
                <tr key={odunc.id}>
                  <td>{odunc.kitapBaslik}</td>
                  <td>{odunc.barkod}</td>
                  <td>{tarihGoster(odunc.alisTarihi)}</td>
                  <td>{odunc.iadeTarihi ? tarihGoster(odunc.iadeTarihi) : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
