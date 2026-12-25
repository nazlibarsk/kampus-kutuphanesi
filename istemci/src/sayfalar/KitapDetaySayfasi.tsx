import { useState } from 'react';
import { Link, useLocation, useParams } from 'react-router';
import { useVeri } from '../hooks/useVeri.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { kitapGetir } from '../api/kitaplar.ts';
import { rezervasyonYap } from '../api/rezervasyonlar.ts';
import { ApiHatasi } from '../api/istemci.ts';
import type { KitapDetay, NushaDurumu } from '../tipler.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { KitapKapagi } from '../bilesenler/KitapKapagi.tsx';
import { KitapYonetimi, type Mesaj } from '../bilesenler/KitapYonetimi.tsx';

const DURUM_ETIKETI: Record<NushaDurumu, string> = {
  rafta: 'Rafta',
  oduncte: 'Ödünçte',
  kayip: 'Kayıp',
};

// KitapKarti'nın bıraktığı katalog adresi; yoksa (adres doğrudan açıldıysa) ya da
// beklenmeyen bir değerse kataloğun başı. Yalnız '/' ya da '/?…' kabul edilir.
function katalogaDonusAdresi(state: unknown): string {
  const adres = (state as { katalogAdresi?: unknown } | null)?.katalogAdresi;
  return typeof adres === 'string' && (adres === '/' || adres.startsWith('/?')) ? adres : '/';
}

// '/kitaplar/:id' rotası. Adresteki id geçersizse sunucuya sorulmadan "bulunamadı".
// Asıl içerik KitapDetayi'nda; key={id} sayesinde başka bir kitaba geçilince React onu
// sıfırdan kurar, önceki kitabın rezervasyon mesajı ve düğme durumu ekranda kalmaz.
export function KitapDetaySayfasi() {
  const { id: idMetni } = useParams();
  const id = Number(idMetni);
  const katalogAdresi = katalogaDonusAdresi(useLocation().state);

  if (!Number.isInteger(id) || id <= 0) {
    return (
      <section className="bolum">
        <HataMesaji mesaj="Kitap bulunamadı." />
        <Link to={katalogAdresi} className="geri-baglanti">
          ‹ Kataloğa dön
        </Link>
      </section>
    );
  }
  return <KitapDetayi key={id} id={id} katalogAdresi={katalogAdresi} />;
}

interface KitapDetayiProps {
  id: number;
  katalogAdresi: string;
}

function KitapDetayi({ id, katalogAdresi }: KitapDetayiProps) {
  const { kullanici, token, oturumSuresiDoldu } = useOturum();
  const [yenile, setYenile] = useState(0); // artınca kitap yeniden çekilir
  const [mesaj, setMesaj] = useState<Mesaj | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [rezerveEdildi, setRezerveEdildi] = useState(false);

  const durum = useVeri<KitapDetay>((signal) => kitapGetir(id, signal), [id, yenile]);

  async function rezerveEt() {
    if (gonderiliyor) return; // çift gönderime karşı
    setGonderiliyor(true);
    setMesaj(null);
    try {
      await rezervasyonYap({ kitapId: id }, token);
      setMesaj({ tur: 'basari', metin: "Rezervasyon yapıldı (bekliyor). Hesabım'dan takip edebilirsiniz." });
      setRezerveEdildi(true);
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        // Token süresi dolmuş (ders §10.4.4): çıkış; sayfa korumalı değil, ziyaretçi olarak kalır.
        oturumSuresiDoldu();
        setMesaj({ tur: 'hata', metin: 'Oturumunuzun süresi doldu, lütfen tekrar giriş yapın.' });
      } else if (e instanceof ApiHatasi && e.status === 409) {
        // "Zaten sıradasınız" ya da "rafta nüsha var" (kitap o arada iade edilmiş olabilir):
        // sunucunun mesajı gösterilir ve kitap yeniden çekilir; mesaj ayrı state'te kalır.
        setMesaj({ tur: 'hata', metin: typeof e.detail === 'string' ? e.detail : 'Rezervasyon yapılamadı.' });
        setYenile((n) => n + 1);
      } else if (e instanceof ApiHatasi && typeof e.detail === 'string') {
        setMesaj({ tur: 'hata', metin: e.detail });
      } else {
        setMesaj({ tur: 'hata', metin: e instanceof Error ? e.message : 'Beklenmeyen bir hata oluştu.' });
      }
    } finally {
      setGonderiliyor(false);
    }
  }

  // Rezervasyon alanı: rafta nüsha varsa bilgi (kütüphaneciye değil: ödünç alan o değil);
  // yoksa üyeye düğme, ziyaretçiye giriş bağlantısı (girişten sonra bu kitaba döner),
  // kütüphaneciye düğme yok (sunucu 403).
  function rezervasyonAlani(kitap: KitapDetay) {
    if (kitap.raftaSayisi > 0) {
      return kullanici?.rol === 'kutuphaneci' ? null : (
        <p>Rafta nüsha var, kütüphaneden ödünç alabilirsiniz.</p>
      );
    }
    if (kullanici === null) {
      return (
        <p>
          Rafta nüsha yok.{' '}
          <Link to="/giris" state={{ geldigiYer: `/kitaplar/${id}` }}>
            Rezervasyon için giriş yapın
          </Link>
        </p>
      );
    }
    if (kullanici.rol !== 'uye') {
      return <p>Rafta nüsha yok.</p>;
    }
    return (
      <p>
        Rafta nüsha yok.{' '}
        <button type="button" onClick={rezerveEt} disabled={gonderiliyor || rezerveEdildi}>
          {gonderiliyor ? 'Gönderiliyor…' : 'Rezerve et'}
        </button>
      </p>
    );
  }

  return (
    <section className="bolum">
      <Link to={katalogAdresi} className="geri-baglanti">
        ‹ Kataloğa dön
      </Link>

      {mesaj && (
        <p
          className={mesaj.tur === 'basari' ? 'bilgi' : 'sayfa-hata'}
          role={mesaj.tur === 'basari' ? 'status' : 'alert'}
        >
          {mesaj.metin}
        </p>
      )}

      {durum.tur === 'yukleniyor' && <Yukleniyor />}
      {durum.tur === 'hata' && <HataMesaji mesaj={durum.mesaj} />}
      {durum.tur === 'basarili' && (
        <>
          {/* Solda kapak, sağda bilgiler; dar ekranda kapak üstte (flex-wrap) */}
          <div className="kart kitap-bilgisi">
            <KitapKapagi kitap={durum.veri} />
            <div className="kitap-bilgisi-metin">
              <h2>{durum.veri.baslik}</h2>
              <p>
                {durum.veri.yazar} · {durum.veri.yayinYili} · {durum.veri.kategori}
              </p>
              <p>ISBN: {durum.veri.isbn}</p>
              <p>
                Rafta: {durum.veri.raftaSayisi} / {durum.veri.nushalar.length} nüsha
              </p>
              {rezervasyonAlani(durum.veri)}
            </div>
          </div>

          {/* Kütüphaneciye düğmeli nüsha tablosu yönetim kutusunda; diğerlerine düz tablo */}
          {kullanici?.rol === 'kutuphaneci' ? (
            <KitapYonetimi
              kitap={durum.veri}
              katalogAdresi={katalogAdresi}
              onMesaj={setMesaj}
              onDegisti={() => setYenile((n) => n + 1)}
            />
          ) : durum.veri.nushalar.length === 0 ? (
            <p>Bu kitabın henüz nüshası yok.</p>
          ) : (
            <div className="tablo-kaydirma">
              <table className="nusha-tablosu">
                <caption>Nüshalar</caption>
                <thead>
                  <tr>
                    <th scope="col">Barkod</th>
                    <th scope="col">Durum</th>
                  </tr>
                </thead>
                <tbody>
                  {durum.veri.nushalar.map((nusha) => (
                    <tr key={nusha.id}>
                      <td>{nusha.barkod}</td>
                      <td>
                        <span className={`rozet rozet-${nusha.durum}`}>{DURUM_ETIKETI[nusha.durum]}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </section>
  );
}
