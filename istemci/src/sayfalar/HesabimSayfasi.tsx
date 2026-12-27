import { useState } from 'react';
import { Link } from 'react-router';
import { useVeri } from '../hooks/useVeri.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { gorunenAd, profilEksikMi, useProfil } from '../hooks/useProfil.ts';
import { useBildirim } from '../hooks/useBildirim.ts';
import { ODUNC_LIMITI, benimOdunclerimiGetir } from '../api/oduncler.ts';
import { benimRezervasyonlarimiGetir, rezervasyonIptal } from '../api/rezervasyonlar.ts';
import { ApiHatasi } from '../api/istemci.ts';
import { gecikmisMi, gunAraligi, oduncDurumu, tarihGoster } from '../tarih.ts';
import type { Odunc, Rezervasyon, RezervasyonDurumu } from '../tipler.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { KitapKapagi } from '../bilesenler/KitapKapagi.tsx';
import { OgrenciKarti } from '../bilesenler/OgrenciKarti.tsx';
import { ProfilUyarisi } from '../bilesenler/ProfilUyarisi.tsx';
import { OkumaKartlari } from '../bilesenler/OkumaKartlari.tsx';

const GECMIS_ILK = 5; // okuma geçmişinde ilk görünen satır sayısı; fazlası "Hepsini göster" ile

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
  const { profilDurumu } = useProfil();
  const { hazirSayaci } = useBildirim();
  const [rezervasyonYenile, setRezervasyonYenile] = useState(0); // artınca liste yeniden çekilir
  const [mesaj, setMesaj] = useState<Mesaj | null>(null); // yeniden çekmede kaybolmaz
  const [iptalSuruyor, setIptalSuruyor] = useState(false);
  const [hepsiAcik, setHepsiAcik] = useState(false); // okuma geçmişinin tamamı görünsün mü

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
    // hazirSayaci: canlı bildirim (E1) gelince liste kendiliğinden yeniden çekilir ("Hazır" görünür)
    [token, rezervasyonYenile, hazirSayaci],
  );

  async function iptalEt(rezervasyon: Rezervasyon) {
    if (iptalSuruyor) return; // çift istek gitmesin
    if (!window.confirm(`"${rezervasyon.kitapBaslik}" rezervasyonunu iptal etmek istiyor musun?`)) {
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
  // Okuma geçmişi: en son iade edilen üstte (ISO metinler alfabetik sırayla tarih sırasıdır).
  // filter yeni dizi döndürür; sort state'teki diziyi değiştirmez.
  const gecmis =
    oduncler.tur === 'basarili'
      ? oduncler.veri
          .filter((odunc) => odunc.durum === 'iade_edildi')
          .sort((a, b) => (b.iadeTarihi ?? '').localeCompare(a.iadeTarihi ?? ''))
      : null;
  const siradakiSayisi =
    rezervasyonlar.tur === 'basarili' ? rezervasyonlar.veri.filter(aktifRezervasyonMu).length : null;
  // Aynı hata bir kez görünür: iki istek de düştüyse (ör. sunucu kapalı) tek mesaj sayfanın üstünde;
  // ödünç isteği iki bölümü besler, hatası yalnız "Elindeki kitaplar"da gösterilir.
  const ikisiHata = oduncler.tur === 'hata' && rezervasyonlar.tur === 'hata';

  return (
    <section className="bolum hesabim">
      {/* Kütüphaneci bu sayfaya gelmez (KorumaliRota panele yönlendirir): üst kart hep öğrencinin */}
      {kullanici && (
        <section className="hesap-ust oturum-lacivert desen-halka">
          <div className="hesap-ust-sol">
            {/* Ad soyad; boşsa (ya da profil henüz okunmadıysa) öğrenci numarası */}
            <h2>Merhaba, {gorunenAd(profilDurumu, kullanici.kullaniciAdi)}</h2>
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
          <OgrenciKarti
            ad={gorunenAd(profilDurumu, kullanici.kullaniciAdi)}
            uyeNo={kullanici.id}
            okulNo={kullanici.kullaniciAdi}
            bolum={profilDurumu.tur === 'hazir' ? profilDurumu.profil.bolum : null}
            ayinOkuru={profilDurumu.tur === 'hazir' ? profilDurumu.profil.ayinOkuru : null}
          />
        </section>
      )}

      {profilEksikMi(profilDurumu) && (
        <ProfilUyarisi aciklama="Kitap ödünç alabilmek için Profilim'deki bilgileri doldurman gerekiyor.">
          <Link to="/profil" className="dolu-dugme">
            Bilgilerimi tamamla
          </Link>
        </ProfilUyarisi>
      )}

      {ikisiHata && <HataMesaji mesaj={oduncler.mesaj} />}

      {/* Okuma hedefi ve rozetler: kendi isteği; düşerse sayfanın geri kalanı çalışır.
          key: hesap değişirse bileşen sıfırdan kurulur, önceki kişinin özeti görünmez. */}
      {kullanici && <OkumaKartlari key={token} hataGoster={!ikisiHata} />}

      <section className="hesap-bolumu">
        <h3>Elindeki kitaplar</h3>
        {oduncler.tur === 'yukleniyor' && <Yukleniyor />}
        {oduncler.tur === 'hata' && !ikisiHata && <HataMesaji mesaj={oduncler.mesaj} />}
        {aktifler &&
          (aktifler.length === 0 ? (
            <p>Elinde kitap yok.</p>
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
        {rezervasyonlar.tur === 'hata' && !ikisiHata && <HataMesaji mesaj={rezervasyonlar.mesaj} />}
        {rezervasyonlar.tur === 'basarili' &&
          (rezervasyonlar.veri.length === 0 ? (
            <p>Rezervasyonun yok.</p>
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
                    {/* Hazırsa nüsha bu öğrenciye ayrılmıştır: kütüphaneden alacağı nüshanın barkodu */}
                    <span className="satir-alt">
                      {rezervasyon.durum === 'hazir'
                        ? `Hazır, kütüphaneden al${rezervasyon.barkod ? ` · Kitap barkodu ${rezervasyon.barkod}` : ''}`
                        : `${tarihGoster(rezervasyon.olusturmaZamani)} tarihinde sıraya girdin`}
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
        <div className="kart-baslik-satiri">
          <h3>Okuma geçmişin</h3>
          {gecmis && <span className="satir-alt">{gecmis.length} kitap</span>}
        </div>
        {oduncler.tur === 'yukleniyor' && <Yukleniyor />}
        {/* Hata burada tekrarlanmaz: yukarıda (Elindeki kitaplar ya da sayfanın üstünde) bir kez görünür */}
        {gecmis &&
          (gecmis.length === 0 ? (
            <p>Henüz geri verdiğin kitap yok.</p>
          ) : (
            <>
              <ul className="satir-listesi">
                {(hepsiAcik ? gecmis : gecmis.slice(0, GECMIS_ILK)).map((odunc) => (
                  <GecmisSatiri key={odunc.id} odunc={odunc} />
                ))}
              </ul>
              {!hepsiAcik && gecmis.length > GECMIS_ILK && (
                <p className="hepsini-goster">
                  <button type="button" className="ikincil-dugme" onClick={() => setHepsiAcik(true)}>
                    Hepsini göster
                  </button>
                </p>
              )}
            </>
          ))}
      </section>
    </section>
  );
}

interface GecmisSatiriProps {
  odunc: Odunc;
}

// Okuma geçmişinde bir satır (rezervasyon satırlarıyla aynı düzen): 44px kapak, kitap adı
// (detaya bağlantı), alış/iade tarihi ve kaç gün kaldığı; sağda zamanında/geç etiketi.
// Günler takvim günüyle (gunAraligi → gunFarki). Geç mi kararı: iade GÜNÜ son iade gününden sonra mı.
function GecmisSatiri({ odunc }: GecmisSatiriProps) {
  // iade_edildi ödünçte sunucu iade tarihini her zaman doldurur; yine de yoksa alış tarihi kullanılır.
  const iadeTarihi = odunc.iadeTarihi ?? odunc.alisTarihi;
  const kaldigiGun = gunAraligi(odunc.alisTarihi, iadeTarihi);
  const gecGun = gunAraligi(odunc.sonIadeTarihi, iadeTarihi);
  return (
    <li className="liste-satiri">
      <div className="kapak-44">
        <KitapKapagi kitap={{ id: odunc.kitapId, baslik: odunc.kitapBaslik }} yazisiz />
      </div>
      <div className="satir-metin">
        <Link to={`/kitaplar/${odunc.kitapId}`} className="satir-baslik">
          {odunc.kitapBaslik}
        </Link>
        <span className="satir-alt">
          Alış {tarihGoster(odunc.alisTarihi)} · İade {tarihGoster(iadeTarihi)} ·{' '}
          <strong>{kaldigiGun === 0 ? 'aynı gün verdin' : `${kaldigiGun} gün sende kaldı`}</strong>
        </span>
      </div>
      <div className="gecmis-etiket">
        {gecGun > 0 ? (
          <span className="rozet rozet-gecikmis">{gecGun} gün geç verdin</span>
        ) : (
          <span className="rozet rozet-suresinde">Zamanında verdin</span>
        )}
      </div>
    </li>
  );
}

// oduncDurumu'nun turu → rozet rengi
const DURUM_ROZETI = { gecikmis: 'rozet-gecikmis', songun: 'rozet-songun', kalan: 'rozet-suresinde' } as const;

interface OduncKartiProps {
  odunc: Odunc;
}

// "Elindeki kitaplar" kartı: kapak, başlık, barkod, son iade, durum. Kartın tamamı
// o ödüncün ekranına (/hesabim/oduncler/:id, süre uzatma E5) giden tek bağlantıdır;
// kitap detayına oradaki "Kitap sayfasını aç" ile gidilir (iç içe bağlantı olmaz).
// Gecikmişte kart kenarı da kırmızımsı; ama işaret yalnız renk değil, yazı da var.
function OduncKarti({ odunc }: OduncKartiProps) {
  const durum = oduncDurumu(odunc);
  return (
    <Link
      to={`/hesabim/oduncler/${odunc.id}`}
      className={gecikmisMi(odunc) ? 'odunc-karti odunc-karti-gecikmis' : 'odunc-karti'}
    >
      <div className="kapak-104">
        <KitapKapagi kitap={{ id: odunc.kitapId, baslik: odunc.kitapBaslik }} />
      </div>
      <div className="odunc-karti-bilgi">
        <h4>{odunc.kitapBaslik}</h4>
        <p className="satir-alt">Barkod {odunc.barkod}</p>
        <p>
          Son iade: <strong>{tarihGoster(odunc.sonIadeTarihi)}</strong>
        </p>
        <span className={`rozet ${DURUM_ROZETI[durum.tur]}`}>{durum.metin}</span>
      </div>
    </Link>
  );
}
