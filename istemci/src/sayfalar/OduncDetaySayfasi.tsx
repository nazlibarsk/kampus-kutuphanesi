import { useState } from 'react';
import { Link, useParams } from 'react-router';
import { useVeri } from '../hooks/useVeri.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { benimOdunclerimiGetir, sureUzat } from '../api/oduncler.ts';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';
import { gecenSureOrani, gecikmisMi, oduncDurumu, tarihGoster } from '../tarih.ts';
import type { Odunc } from '../tipler.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { KitapKapagi } from '../bilesenler/KitapKapagi.tsx';
import { Barkod } from '../bilesenler/Barkod.tsx';

interface Mesaj {
  tur: 'basari' | 'hata';
  metin: string;
}

// "Bu ödünç bulunamadı." + Hesabım'a dönüş (geçersiz adres, başkasının, olmayan ya da
// iade edilmiş ödünç: hepsi aynı mesaj; başkasının ödüncünün varlığı da belli olmaz).
function Bulunamadi({ mesaj = 'Bu ödünç bulunamadı.' }: { mesaj?: string }) {
  return (
    <section className="bolum">
      <h2>Ödünç</h2>
      <HataMesaji mesaj={mesaj} />
      <Link to="/hesabim" className="geri-baglanti">
        ‹ Hesabım'a dön
      </Link>
    </section>
  );
}

// '/hesabim/oduncler/:id' (KorumaliRota içinde). Ayrı bir "tek ödünç" uç noktası yok:
// ödünç kişinin kendi listesinden (/oduncler/benim) bulunur, böylece başkasının
// ödüncü zaten listede olmaz. E5: süre bir kez 7 gün uzatılabilir.
export function OduncDetaySayfasi() {
  const { id: idMetni } = useParams();
  const id = Number(idMetni);
  if (!Number.isInteger(id) || id <= 0) {
    return <Bulunamadi />;
  }
  // key={id}: başka bir ödünce geçilince mesaj ve uzatma sonucu sıfırlanır
  return <OduncDetayi key={id} id={id} />;
}

function OduncDetayi({ id }: { id: number }) {
  const { token, oturumSuresiDoldu } = useOturum();
  const [mesaj, setMesaj] = useState<Mesaj | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  // Uzatma başarılıysa sunucunun döndürdüğü güncel ödünç (liste yeniden çekilmez)
  const [uzatilmis, setUzatilmis] = useState<Odunc | null>(null);

  const durum = useVeri<Odunc[]>(async (signal) => {
    try {
      return await benimOdunclerimiGetir(token, signal);
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) oturumSuresiDoldu(); // ders §10.4.4
      throw e;
    }
  }, [token]);

  if (durum.tur === 'yukleniyor') return <Yukleniyor />;
  if (durum.tur === 'hata') return <Bulunamadi mesaj={durum.mesaj} />;

  const listedeki = durum.veri.find((odunc) => odunc.id === id);
  if (listedeki === undefined || listedeki.durum !== 'aktif') {
    return <Bulunamadi />;
  }
  const odunc = uzatilmis ?? listedeki;
  const gecikmis = gecikmisMi(odunc);
  const yazi = oduncDurumu(odunc);
  const oran = gecenSureOrani(odunc);

  async function uzat() {
    if (gonderiliyor) return; // çift istek gitmesin
    if (!window.confirm('Süre yalnız bir kez uzatılabilir. 7 gün uzatılsın mı?')) return;
    setGonderiliyor(true);
    setMesaj(null);
    try {
      const yeni = await sureUzat(id, token);
      setUzatilmis(yeni);
      setMesaj({ tur: 'basari', metin: `Süre uzatıldı. Yeni son iade tarihi: ${tarihGoster(yeni.sonIadeTarihi)}.` });
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        oturumSuresiDoldu(); // KorumaliRota giriş sayfasına götürür, orada süre mesajı
      } else {
        // 409: "Bu kitabı bekleyen var, süre uzatılamaz" vb. (sunucunun Türkçe mesajı)
        setMesaj({ tur: 'hata', metin: hataMetni(e) });
      }
    } finally {
      setGonderiliyor(false);
    }
  }

  // Düğme neden kapalı? (Bekleyen rezervasyonu ekran bilmez; onu sunucunun 409'u söyler.)
  const uzatmaEngeli = odunc.uzatildi
    ? 'Bu ödünç bir kez uzatıldı.'
    : gecikmis
      ? 'Süresi geçmiş ödünç uzatılamaz, kitabı kütüphaneye götür.'
      : null;

  return (
    <section className="bolum odunc-detay">
      <Link to="/hesabim" className="geri-baglanti">
        ‹ Hesabım'a dön
      </Link>

      {mesaj && (
        <p className={mesaj.tur === 'basari' ? 'bilgi' : 'sayfa-hata'} role={mesaj.tur === 'basari' ? 'status' : 'alert'}>
          {mesaj.metin}
        </p>
      )}

      <div className="odunc-detay-izgara">
        <div className="odunc-detay-kapak">
          <KitapKapagi kitap={{ id: odunc.kitapId, baslik: odunc.kitapBaslik }} />
        </div>

        <div className="odunc-detay-icerik">
          <h2>{odunc.kitapBaslik}</h2>
          <p className="satir-alt">Barkod {odunc.barkod}</p>

          <div className="odunc-sure">
            <p className={`odunc-sure-yazi odunc-sure-${yazi.tur}`}>{yazi.metin}</p>
            {/* Görsel çubuk; aynı bilgi yukarıdaki yazıda ve tarihlerde var */}
            <div className={gecikmis ? 'sure-cubugu sure-cubugu-gecikmis' : 'sure-cubugu'} aria-hidden="true">
              <span style={{ width: `${Math.round(oran * 100)}%` }} />
            </div>
            <div className="odunc-sure-tarihler">
              <span>
                Aldığın gün <strong>{tarihGoster(odunc.alisTarihi)}</strong>
              </span>
              <span>
                Son iade <strong>{tarihGoster(odunc.sonIadeTarihi)}</strong>
              </span>
            </div>
          </div>

          <div className="odunc-islem-kartlari">
            <section className="odunc-islem-karti">
              <h3>Biraz daha kalsın</h3>
              <p>Sırada bekleyen kimse yoksa bir kez 7 gün uzatabilirsin.</p>
              {uzatmaEngeli && <p className="satir-alt">{uzatmaEngeli}</p>}
              <button
                type="button"
                className="uzat-dugmesi"
                onClick={uzat}
                disabled={gonderiliyor || uzatmaEngeli !== null}
              >
                {gonderiliyor ? 'Uzatılıyor…' : 'Süreyi uzat'}
              </button>
            </section>

            {/* İade yalnız kütüphanecinin panelinden alınır; öğrenciye iade düğmesi yok */}
            <section className="odunc-islem-karti">
              <h3>Geri vermek için</h3>
              <p>Kitabı götür, kütüphaneci bu barkodu okutup iadeyi alsın.</p>
              <div className="barkod-kutusu">
                <Barkod deger={odunc.barkod} etiket={`Kitap barkodu ${odunc.barkod}`} />
                <p className="barkod-numara">{odunc.barkod}</p>
              </div>
              <Link to={`/kitaplar/${odunc.kitapId}`} className="cerceveli-baglanti">
                Kitap sayfasını aç
              </Link>
            </section>
          </div>
        </div>
      </div>
    </section>
  );
}
