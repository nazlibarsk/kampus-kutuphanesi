import { Link } from 'react-router';
import { useVeri, type VeriDurumu } from '../hooks/useVeri.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { aktifRezervasyonlariGetir } from '../api/rezervasyonlar.ts';
import { ApiHatasi } from '../api/istemci.ts';
import { gunFarki } from '../tarih.ts';
import type { Odunc, Rezervasyon } from '../tipler.ts';
import { Yukleniyor } from './Yukleniyor.tsx';
import { HataMesaji } from './HataMesaji.tsx';
import { KitapKapagi } from './KitapKapagi.tsx';

interface PanelTakipProps {
  tumOduncler: VeriDurumu<Odunc[]>; // panelin zaten çektiği ödünç listesi (ek istek yok)
}

// Panelin "Takip" sekmesi: solda bu hafta geri gelecek kitaplar, sağda aktif rezervasyonlar.
export function PanelTakip({ tumOduncler }: PanelTakipProps) {
  const { token, oturumSuresiDoldu } = useOturum();
  const rezervasyonlar = useVeri<Rezervasyon[]>(async (signal) => {
    try {
      return await aktifRezervasyonlariGetir(token, signal);
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) oturumSuresiDoldu();
      throw e;
    }
  }, [token]);

  return (
    <div className="panel-takip">
      <section>
        <h3>Geri gelecek kitaplar</h3>
        {tumOduncler.tur === 'yukleniyor' && <Yukleniyor />}
        {tumOduncler.tur === 'hata' && <HataMesaji mesaj={tumOduncler.mesaj} />}
        {tumOduncler.tur === 'basarili' && <GeriGelecekler oduncler={tumOduncler.veri} />}
      </section>
      <section>
        <h3>Rezervasyonlar</h3>
        {rezervasyonlar.tur === 'yukleniyor' && <Yukleniyor />}
        {/* Aynı hata iki kez görünmesin (ör. sunucu kapalı): solda gösterildiyse burada yok */}
        {rezervasyonlar.tur === 'hata' && tumOduncler.tur !== 'hata' && <HataMesaji mesaj={rezervasyonlar.mesaj} />}
        {rezervasyonlar.tur === 'basarili' && <RezervasyonOzeti rezervasyonlar={rezervasyonlar.veri} />}
      </section>
    </div>
  );
}

interface Grup {
  ad: string;
  oduncler: Odunc[];
  gecikmis?: boolean;
}

// Aktif ödünçler son iade GÜNÜNE göre gruplanır (gunFarki, takvim günü): geçmiş → Gecikenler,
// 0 → Bugün, 1 → Yarın, 2-6 → Bu hafta (yarından sonraki 5 gün). Daha ilerisi gösterilmez.
// Boş grup çizilmez. Her grupta son iade tarihi en eski üstte.
function GeriGelecekler({ oduncler }: { oduncler: Odunc[] }) {
  const aktifler = oduncler
    .filter((o) => o.durum === 'aktif')
    .sort((a, b) => a.sonIadeTarihi.localeCompare(b.sonIadeTarihi));
  const gruplar: Grup[] = [
    { ad: 'Gecikenler', oduncler: aktifler.filter((o) => gunFarki(o.sonIadeTarihi) < 0), gecikmis: true },
    { ad: 'Bugün', oduncler: aktifler.filter((o) => gunFarki(o.sonIadeTarihi) === 0) },
    { ad: 'Yarın', oduncler: aktifler.filter((o) => gunFarki(o.sonIadeTarihi) === 1) },
    {
      ad: 'Bu hafta',
      oduncler: aktifler.filter((o) => gunFarki(o.sonIadeTarihi) >= 2 && gunFarki(o.sonIadeTarihi) <= 6),
    },
  ].filter((g) => g.oduncler.length > 0);

  if (gruplar.length === 0) {
    return <p className="panel-bos">Bu hafta gelecek kitap yok.</p>;
  }
  return (
    <>
      {gruplar.map((grup) => (
        <div key={grup.ad} className="takip-grubu">
          <div className="takip-grubu-ust">
            <h4 className={grup.gecikmis ? 'takip-gecikmis' : undefined}>{grup.ad}</h4>
            <span className="panel-satir-alt">{grup.oduncler.length} kitap</span>
          </div>
          <ul className="panel-liste">
            {grup.oduncler.map((odunc) => {
              const gun = gunFarki(odunc.sonIadeTarihi);
              return (
                <li key={odunc.id} className="panel-satir takip-satiri">
                  <div className="panel-satir-kapak kapak-44">
                    <KitapKapagi kitap={{ id: odunc.kitapId, baslik: odunc.kitapBaslik }} yazisiz />
                  </div>
                  <div className="panel-satir-ana">
                    <Link to={`/kitaplar/${odunc.kitapId}`} className="panel-satir-baslik">
                      {odunc.kitapBaslik}
                    </Link>
                    <span className="panel-satir-alt">
                      {odunc.barkod} · {odunc.kullaniciAdi}
                      {gun < 0 && ` · ${-gun} gün gecikti`}
                    </span>
                  </div>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </>
  );
}

interface BekleyenKitap {
  kitapId: number;
  kitapBaslik: string;
  sira: Rezervasyon[]; // sunucunun sırasıyla (önce gelen önde)
}

// Önce hazır olanlar (her biri bir satır), sonra bekleyenler kitap başına tek satır.
// Sunucu listeyi sıra kuralıyla verir (olusturma zamanı, eşitse id); gruplamada sıra korunur,
// bu yüzden her kitabın ilk kaydı "ilk sıradaki"dir. Hazır grup yalnız veri varsa görünür.
function RezervasyonOzeti({ rezervasyonlar }: { rezervasyonlar: Rezervasyon[] }) {
  const hazirlar = rezervasyonlar.filter((r) => r.durum === 'hazir');
  const bekleyenler: BekleyenKitap[] = [];
  for (const r of rezervasyonlar) {
    if (r.durum !== 'bekliyor') continue;
    const kitap = bekleyenler.find((k) => k.kitapId === r.kitapId);
    if (kitap) kitap.sira.push(r);
    else bekleyenler.push({ kitapId: r.kitapId, kitapBaslik: r.kitapBaslik, sira: [r] });
  }

  if (hazirlar.length === 0 && bekleyenler.length === 0) {
    return <p className="panel-bos">Aktif rezervasyon yok.</p>;
  }
  return (
    <ul className="panel-liste">
      {hazirlar.map((r) => (
        <li key={r.id} className="panel-satir takip-satiri">
          <div className="panel-satir-kapak kapak-44">
            <KitapKapagi kitap={{ id: r.kitapId, baslik: r.kitapBaslik }} yazisiz />
          </div>
          <div className="panel-satir-ana">
            <Link to={`/kitaplar/${r.kitapId}`} className="panel-satir-baslik">
              {r.kitapBaslik}
            </Link>
            <span className="panel-satir-alt">
              {r.barkod ? `${r.barkod} · ` : ''}
              {r.kullaniciAdi} için ayrıldı
            </span>
          </div>
          <span className="rozet rozet-rafta">Alınmayı bekliyor</span>
        </li>
      ))}
      {bekleyenler.map((k) => (
        <li key={k.kitapId} className="panel-satir takip-satiri">
          <div className="panel-satir-kapak kapak-44">
            <KitapKapagi kitap={{ id: k.kitapId, baslik: k.kitapBaslik }} yazisiz />
          </div>
          <div className="panel-satir-ana">
            <Link to={`/kitaplar/${k.kitapId}`} className="panel-satir-baslik">
              {k.kitapBaslik}
            </Link>
            <span className="panel-satir-alt">İlk sıradaki {k.sira[0].kullaniciAdi}</span>
          </div>
          <span className="rozet rozet-songun">{k.sira.length} kişi sırada</span>
        </li>
      ))}
    </ul>
  );
}
