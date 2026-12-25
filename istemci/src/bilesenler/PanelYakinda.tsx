import { useState } from 'react';
import { Link } from 'react-router';
import { useVeri } from '../hooks/useVeri.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { kitapEkle, kitapGuncelle, yakindaGelecekleriGetir, type KitapOlusturGirdisi } from '../api/kitaplar.ts';
import { ApiHatasi } from '../api/istemci.ts';
import { gunFarki, tarihGoster } from '../tarih.ts';
import type { Kitap } from '../tipler.ts';
import { Yukleniyor } from './Yukleniyor.tsx';
import { HataMesaji } from './HataMesaji.tsx';
import { KitapKapagi } from './KitapKapagi.tsx';
import { BOS_KITAP_FORMU, KitapFormu, kitapFormAlanlari } from './KitapFormu.tsx';
import { NushaEkleFormu } from './PanelKitaplari.tsx';
import { ayirMetni } from './SonucKarti.tsx';

// Bir satırda açık olan iş (aynı anda tek satır): düzenleme ya da "Geldi, rafa ekle" (nüsha formu)
interface AcikIs {
  kitapId: number;
  is: 'duzenle' | 'nusha';
}

// "10 gün sonra" / "Bugün" / tarihi geçtiyse kırmızı "Tarihi 4 gün geçti"
function kalanYazisi(iso: string): { metin: string; gecti: boolean } {
  const gun = gunFarki(iso);
  if (gun < 0) return { metin: `Tarihi ${-gun} gün geçti`, gecti: true };
  if (gun === 0) return { metin: 'Bugün', gecti: false };
  return { metin: `${gun} gün sonra`, gecti: false };
}

// Panelin "Yakında gelecekler" sekmesi: beklenen tarihi olan, henüz nüshası gelmemiş kitaplar
// (GET /kitaplar/yakinda, en yakın tarih üstte). "Geldi, rafa ekle" nüsha ekleme formunu açar;
// ilk nüsha eklenince sunucu tarihi boşaltır, liste yeniden çekilince kitap buradan çıkar.
export function PanelYakinda() {
  const { token, oturumSuresiDoldu } = useOturum();
  const [yenilemeSayaci, setYenilemeSayaci] = useState(0);
  const [ekleAcik, setEkleAcik] = useState(false);
  const [acikIs, setAcikIs] = useState<AcikIs | null>(null);
  const [mesaj, setMesaj] = useState<string | null>(null); // yeniden çekmede kaybolmaz

  const kitaplar = useVeri<Kitap[]>(async (signal) => {
    try {
      return await yakindaGelecekleriGetir(token, signal);
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) oturumSuresiDoldu();
      throw e;
    }
  }, [token, yenilemeSayaci]);

  function listeyiYenile() {
    setYenilemeSayaci((n) => n + 1);
  }

  // Hata fırlatırsa KitapFormu kendi içinde gösterir (401 dahil); başarıda form temizlenir, açık kalır
  async function gelecekKitapKaydet(girdi: KitapOlusturGirdisi) {
    setMesaj(null);
    const kitap = await kitapEkle(girdi, token);
    setMesaj(`"${kitap.baslik}" yakında gelecekler listesine eklendi.`);
    listeyiYenile();
  }

  async function kitabiGuncelle(kitap: Kitap, girdi: KitapOlusturGirdisi) {
    await kitapGuncelle(kitap.id, girdi, token);
    setAcikIs(null);
    setMesaj(`"${girdi.baslik}" güncellendi.`);
    listeyiYenile();
  }

  function isAcKapa(kitapId: number, is: AcikIs['is']) {
    setMesaj(null);
    setAcikIs(acikIs?.kitapId === kitapId && acikIs.is === is ? null : { kitapId, is });
  }

  return (
    <div className="panel-sekme-icerik">
      <div className="panel-kitaplar-ust">
        <div>
          <h3>Yakında gelecek kitaplar</h3>
          <p className="satir-alt">Öğrenciler bunları katalogda “Yakında” etiketiyle görür.</p>
        </div>
        <button
          type="button"
          aria-expanded={ekleAcik}
          aria-controls="gelecek-kitap-karti"
          onClick={() => setEkleAcik(!ekleAcik)}
        >
          {ekleAcik ? 'Formu kapat' : '+ Gelecek kitap ekle'}
        </button>
      </div>

      {ekleAcik && (
        <section id="gelecek-kitap-karti" className="kart">
          <h4>Gelecek kitap ekle</h4>
          <KitapFormu
            baslangic={BOS_KITAP_FORMU}
            dugmeMetni="Kitabı ekle"
            onKaydet={gelecekKitapKaydet}
            beklenenTarihSor
          />
        </section>
      )}

      {mesaj && (
        <p className="bilgi" role="status">
          {mesaj}
        </p>
      )}

      {kitaplar.tur === 'yukleniyor' && <Yukleniyor />}
      {kitaplar.tur === 'hata' && <HataMesaji mesaj={kitaplar.mesaj} />}
      {kitaplar.tur === 'basarili' &&
        (kitaplar.veri.length === 0 ? (
          <p className="panel-bos">Yakında gelecek kitap yok.</p>
        ) : (
          <ul className="panel-liste">
            {kitaplar.veri.map((kitap) => {
              const tarih = kitap.beklenenTarih ?? '';
              const kalan = kalanYazisi(tarih);
              const duzenleId = `yakinda-duzenle-${kitap.id}`;
              const nushaId = `yakinda-nusha-${kitap.id}`;
              const acik = acikIs?.kitapId === kitap.id ? acikIs.is : null;
              return (
                <li key={kitap.id} className="panel-satir-kapsayici">
                  <div className="panel-satir yakinda-satiri">
                    <div className="panel-satir-kapak kapak-44">
                      <KitapKapagi kitap={kitap} yazisiz />
                    </div>
                    <div className="panel-satir-ana">
                      <Link to={`/kitaplar/${kitap.id}`} className="panel-satir-baslik">
                        {kitap.baslik}
                      </Link>
                      <span className="panel-satir-alt">
                        {kitap.yazar} · {kitap.yayinYili} · {kitap.kategori}
                      </span>
                    </div>
                    <div className="panel-satir-durum">
                      <strong>{tarihGoster(tarih)}</strong>
                      <span className={kalan.gecti ? 'panel-satir-alt tarih-gecti' : 'panel-satir-alt'}>
                        {kalan.metin}
                      </span>
                    </div>
                    <div className="panel-satir-dugmeler">
                      <button
                        type="button"
                        className="ikincil-dugme"
                        aria-expanded={acik === 'nusha'}
                        aria-controls={nushaId}
                        onClick={() => isAcKapa(kitap.id, 'nusha')}
                      >
                        Geldi, rafa ekle
                        <span className="ekran-okuyucu">: {kitap.baslik}</span>
                      </button>
                      <button
                        type="button"
                        className="ikincil-dugme"
                        aria-expanded={acik === 'duzenle'}
                        aria-controls={duzenleId}
                        onClick={() => isAcKapa(kitap.id, 'duzenle')}
                      >
                        Düzenle
                        <span className="ekran-okuyucu">: {kitap.baslik}</span>
                      </button>
                    </div>
                  </div>
                  {acik === 'duzenle' && (
                    <div id={duzenleId} className="panel-satir-form">
                      <KitapFormu
                        baslangic={kitapFormAlanlari(kitap)}
                        dugmeMetni="Değişiklikleri kaydet"
                        onKaydet={(girdi) => kitabiGuncelle(kitap, girdi)}
                        beklenenTarihSor
                      />
                    </div>
                  )}
                  {acik === 'nusha' && (
                    <div id={nushaId} className="panel-satir-form">
                      <NushaEkleFormu
                        kitapId={kitap.id}
                        onEklendi={(nusha) => {
                          setAcikIs(null);
                          // Gelmemiş kitaba yeni rezervasyon yapılamaz (409); tarih sonradan girildiyse
                          // eski bir bekleyen olabilir: sunucu ayırdıysa söylenir.
                          setMesaj(
                            nusha.ayrilanOgrenciNo
                              ? `"${kitap.baslik}" geldi: ${nusha.barkod}. ${ayirMetni(nusha.ayrilanOgrenciNo)} Kitap bu listeden çıktı.`
                              : `"${kitap.baslik}" geldi: ${nusha.barkod} nüshası rafta. Kitap bu listeden çıktı.`,
                          );
                          listeyiYenile();
                        }}
                      />
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        ))}
    </div>
  );
}
