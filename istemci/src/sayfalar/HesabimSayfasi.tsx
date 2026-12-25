import { useState } from 'react';
import { Link } from 'react-router';
import { useVeri } from '../hooks/useVeri.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { benimOdunclerimiGetir } from '../api/oduncler.ts';
import { benimRezervasyonlarimiGetir, rezervasyonIptal } from '../api/rezervasyonlar.ts';
import { ApiHatasi } from '../api/istemci.ts';
import { gecikmisMi, gunFarki, tarihGoster } from '../tarih.ts';
import type { Odunc, Rezervasyon, RezervasyonDurumu } from '../tipler.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { KitapKapagi } from '../bilesenler/KitapKapagi.tsx';
import { OgrenciKarti } from '../bilesenler/OgrenciKarti.tsx';

const ODUNC_LIMITI = 3; // sunucudaki kural (Z5): en çok 3 aktif ödünç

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

  // Üst karttaki sayılar; veri yüklenirken (ya da hata varsa) 0 değil "–".
  const aktifler =
    oduncler.tur === 'basarili'
      ? oduncler.veri
          .filter((odunc) => odunc.durum === 'aktif')
          .sort((a, b) => a.sonIadeTarihi.localeCompare(b.sonIadeTarihi))
      : null;
  const gecmis = oduncler.tur === 'basarili' ? oduncler.veri.filter((odunc) => odunc.durum === 'iade_edildi') : null;
  const siradakiSayisi =
    rezervasyonlar.tur === 'basarili' ? rezervasyonlar.veri.filter(aktifRezervasyonMu).length : null;

  return (
    <section className="bolum hesabim">
      {/* Üst kart ve dijital kart yalnız öğrencide; kütüphaneci aynı listeleri görür (karar 8) */}
      {kullanici?.rol === 'uye' ? (
        <section className="hesap-ust oturum-lacivert desen-halka">
          <div className="hesap-ust-sol">
            <h2>Merhaba, {kullanici.kullaniciAdi}</h2>
            <p>Ödünç alırken kütüphaneciye kartını göster.</p>
            <ul className="hesap-sayilar">
              <li>
                <span className="hesap-sayi">{aktifler ? `${aktifler.length} / ${ODUNC_LIMITI}` : '–'}</span>
                <span>Elindeki kitap</span>
              </li>
              <li>
                <span className="hesap-sayi">{aktifler ? aktifler.filter(gecikmisMi).length : '–'}</span>
                <span>Gecikmiş</span>
              </li>
              <li>
                <span className="hesap-sayi">{siradakiSayisi ?? '–'}</span>
                <span>Sırada beklediğin</span>
              </li>
            </ul>
          </div>
          <OgrenciKarti kullaniciAdi={kullanici.kullaniciAdi} uyeNo={kullanici.id} />
        </section>
      ) : (
        <h2>Hesabım</h2>
      )}

      <section className="hesap-bolumu">
        <h3>Elindeki kitaplar</h3>
        {oduncler.tur === 'yukleniyor' && <Yukleniyor />}
        {oduncler.tur === 'hata' && <HataMesaji mesaj={oduncler.mesaj} />}
        {aktifler &&
          (aktifler.length === 0 ? (
            <p>Aktif ödüncünüz yok.</p>
          ) : (
            <div className="odunc-kartlari">
              {aktifler.map((odunc) => (
                <OduncKarti key={odunc.id} odunc={odunc} />
              ))}
            </div>
          ))}
      </section>

      <section className="hesap-bolumu">
        <h3>Rezervasyonların</h3>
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
            <ul className="satir-listesi">
              {rezervasyonlar.veri.map((rezervasyon) => (
                <li key={rezervasyon.id} className="liste-satiri">
                  <div className="kapak-44">
                    <KitapKapagi kitap={{ id: rezervasyon.kitapId, baslik: rezervasyon.kitapBaslik }} yazisiz />
                  </div>
                  <div className="satir-metin">
                    <Link to={`/kitaplar/${rezervasyon.kitapId}`} className="satir-baslik">
                      {rezervasyon.kitapBaslik}
                    </Link>
                    <span className="satir-alt">
                      {tarihGoster(rezervasyon.olusturmaZamani)} tarihinde sıraya girdin
                    </span>
                  </div>
                  <span className={`rozet rozet-${rezervasyon.durum}`}>
                    {REZERVASYON_ETIKETI[rezervasyon.durum]}
                  </span>
                  {/* Düğme olmayan satırlarda da yer ayrılır: rozetler hizalı kalır */}
                  <div className="satir-islem">
                    {aktifRezervasyonMu(rezervasyon) && (
                      <button
                        type="button"
                        className="ikincil-dugme"
                        disabled={iptalSuruyor}
                        onClick={() => iptalEt(rezervasyon)}
                      >
                        İptal et
                      </button>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          ))}
      </section>

      <section className="hesap-bolumu">
        <h3>Geri verdiklerin</h3>
        {oduncler.tur === 'yukleniyor' && <Yukleniyor />}
        {oduncler.tur === 'hata' && <HataMesaji mesaj={oduncler.mesaj} />}
        {gecmis &&
          (gecmis.length === 0 ? (
            <p>Henüz iade ettiğiniz bir ödünç yok.</p>
          ) : (
            // Sunucu sırası: en yeni üstte
            <ul className="satir-listesi">
              {gecmis.map((odunc) => (
                <li key={odunc.id} className="liste-satiri">
                  <div className="kapak-30">
                    <KitapKapagi kitap={{ id: odunc.kitapId, baslik: odunc.kitapBaslik }} yazisiz />
                  </div>
                  <span className="satir-metin">{odunc.kitapBaslik}</span>
                  <span className="satir-tarih">
                    {tarihGoster(odunc.alisTarihi)} – {odunc.iadeTarihi ? tarihGoster(odunc.iadeTarihi) : '—'}
                  </span>
                </li>
              ))}
            </ul>
          ))}
      </section>
    </section>
  );
}

// Aktif ödüncün durum etiketi: takvim günü farkıyla (gunFarki). Gecikme kararı yine
// ödevin gecikmisMi tanımıyla verilir; aynı gün saati geçtiyse "Süresi bugün doldu".
function oduncDurumu(odunc: Odunc): { metin: string; sinif: string } {
  const gun = gunFarki(odunc.sonIadeTarihi);
  if (gun < 0) return { metin: `${-gun} gün gecikti`, sinif: 'rozet-gecikmis' };
  if (gun === 0) {
    return gecikmisMi(odunc)
      ? { metin: 'Süresi bugün doldu', sinif: 'rozet-gecikmis' }
      : { metin: 'Bugün son gün', sinif: 'rozet-songun' };
  }
  return { metin: `${gun} gün kaldı`, sinif: 'rozet-suresinde' };
}

interface OduncKartiProps {
  odunc: Odunc;
}

// "Elindeki kitaplar" kartı: kapak, başlık (detay bağlantısı), barkod, son iade, durum.
// Gecikmişte kart kenarı da kırmızımsı; ama işaret yalnız renk değil, yazı da var.
function OduncKarti({ odunc }: OduncKartiProps) {
  const durum = oduncDurumu(odunc);
  return (
    <article className={gecikmisMi(odunc) ? 'odunc-karti odunc-karti-gecikmis' : 'odunc-karti'}>
      <div className="kapak-104">
        <KitapKapagi kitap={{ id: odunc.kitapId, baslik: odunc.kitapBaslik }} />
      </div>
      <div className="odunc-karti-bilgi">
        <h4>
          <Link to={`/kitaplar/${odunc.kitapId}`}>{odunc.kitapBaslik}</Link>
        </h4>
        <p className="satir-alt">Barkod {odunc.barkod}</p>
        <p>
          Son iade: <strong>{tarihGoster(odunc.sonIadeTarihi)}</strong>
        </p>
        <span className={`rozet ${durum.sinif}`}>{durum.metin}</span>
      </div>
    </article>
  );
}
