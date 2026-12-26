import { useState, type FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router';
import { useVeri } from '../hooks/useVeri.ts';
import { useOturum } from '../hooks/useOturum.ts';
import {
  SAYFA_BOYUTU,
  kitapEkle,
  kitapGuncelle,
  kitapSil,
  kitaplariGetir,
  nushaEkle,
  sayfaNumarasi,
  type KitapOlusturGirdisi,
} from '../api/kitaplar.ts';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';
import type { KitapListeOgesi, NushaIslemSonucu } from '../tipler.ts';
import { Yukleniyor } from './Yukleniyor.tsx';
import { ayirMetni } from './SonucKarti.tsx';
import { HataMesaji } from './HataMesaji.tsx';
import { KitapKapagi } from './KitapKapagi.tsx';
import { BOS_KITAP_FORMU, KitapFormu, kitapFormAlanlari } from './KitapFormu.tsx';

interface Mesaj {
  tur: 'basari' | 'hata';
  metin: string;
}

// Bir satırda açık olan iş: düzenleme formu ya da nüsha ekleme formu (aynı anda tek satır).
interface AcikIs {
  kitapId: number;
  is: 'duzenle' | 'nusha';
}

// Panelin "Kitaplar" sekmesi (ödev §1.1: kütüphaneci kitap ekler, düzenler, siler; nüsha ekler).
// Liste katalog uç noktasından sayfa sayfa (20) gelir, her kitapta rafta / toplam nüsha sayısı var.
// Nüshayı kayıp yapma / rafa koyma / barkod düzeltme / silme kitap sayfasındaki "Kitap yönetimi"
// kutusunda kalır (kitap adı oraya bağlantı). Başarılı işlemden sonra liste yeniden çekilir.
// Sayfa adreste (?sekme=kitaplar&sayfa=2, katalogdaki gibi): yenileyince ve geri tuşunda korunur.
export function PanelKitaplari() {
  const { token, oturumSuresiDoldu } = useOturum();
  const [aramaParametreleri, setAramaParametreleri] = useSearchParams();
  const sayfa = sayfaNumarasi(aramaParametreleri.get('sayfa'));
  const [yenilemeSayaci, setYenilemeSayaci] = useState(0);
  const [mesaj, setMesaj] = useState<Mesaj | null>(null);
  const [ekleAcik, setEkleAcik] = useState(false);
  const [eklenenKitap, setEklenenKitap] = useState<{ id: number; baslik: string } | null>(null);
  const [acikIs, setAcikIs] = useState<AcikIs | null>(null);
  const [islemSuruyor, setIslemSuruyor] = useState(false); // silme sürerken düğmeler kapalı

  const kitaplar = useVeri<KitapListeOgesi[]>(
    (signal) => kitaplariGetir({ kategori: '', sayfa }, signal),
    [sayfa, yenilemeSayaci],
  );

  function listeyiYenile() {
    setYenilemeSayaci((n) => n + 1);
  }

  // Sekme parametresi korunur, sayfa değişir (tarih kaydına eklenir: geri tuşu önceki sayfa).
  function sayfayaGit(yeniSayfa: number) {
    const yeni = new URLSearchParams(aramaParametreleri);
    yeni.set('sayfa', String(yeniSayfa));
    setAcikIs(null);
    setMesaj(null);
    setAramaParametreleri(yeni);
  }

  // Ortak hata işleme: 401 → oturum süresi doldu; diğerleri → sunucunun mesajı
  function hatayiGoster(e: unknown) {
    if (e instanceof ApiHatasi && e.status === 401) {
      oturumSuresiDoldu();
      return;
    }
    setMesaj({ tur: 'hata', metin: hataMetni(e) });
  }

  // Yeni kitap: hata fırlatırsa KitapFormu kendi içinde gösterir; başarıda form temizlenir, açık kalır
  async function yeniKitapKaydet(girdi: KitapOlusturGirdisi) {
    setEklenenKitap(null);
    setMesaj(null);
    const kitap = await kitapEkle(girdi, token);
    setEklenenKitap({ id: kitap.id, baslik: kitap.baslik });
    listeyiYenile();
  }

  async function kitabiGuncelle(kitap: KitapListeOgesi, girdi: KitapOlusturGirdisi) {
    await kitapGuncelle(kitap.id, girdi, token); // hata → KitapFormu gösterir (401 dahil)
    setAcikIs(null);
    setMesaj({ tur: 'basari', metin: `"${girdi.baslik}" güncellendi.` });
    listeyiYenile();
  }

  async function kitabiSil(kitap: KitapListeOgesi) {
    if (!window.confirm(`"${kitap.baslik}" ve tüm nüshaları silinsin mi? Bu işlem geri alınamaz.`)) {
      return;
    }
    setIslemSuruyor(true);
    setMesaj(null);
    try {
      await kitapSil(kitap.id, token);
      setAcikIs(null);
      setMesaj({ tur: 'basari', metin: `"${kitap.baslik}" silindi.` });
      listeyiYenile();
    } catch (e) {
      hatayiGoster(e); // ör. 409 "Bu kitabın ödünçteki nüshası var, silinemez"
    } finally {
      setIslemSuruyor(false);
    }
  }

  function isAcKapa(kitapId: number, is: AcikIs['is']) {
    setMesaj(null);
    setAcikIs(acikIs?.kitapId === kitapId && acikIs.is === is ? null : { kitapId, is });
  }

  return (
    <div className="panel-sekme-icerik">
      <div className="panel-kitaplar-ust">
        <h3>Kitaplar</h3>
        <button
          type="button"
          aria-expanded={ekleAcik}
          aria-controls="yeni-kitap-karti"
          onClick={() => {
            setEkleAcik(!ekleAcik);
            setEklenenKitap(null);
          }}
        >
          {ekleAcik ? 'Formu kapat' : '+ Yeni kitap ekle'}
        </button>
      </div>

      {ekleAcik && (
        <section id="yeni-kitap-karti" className="kart">
          <h4>Yeni kitap ekle</h4>
          {eklenenKitap && (
            <p className="bilgi" role="status">
              "{eklenenKitap.baslik}" eklendi. Listeden "Nüsha ekle" ile nüshasını ekleyin ya da{' '}
              <Link to={`/kitaplar/${eklenenKitap.id}`}>kitap sayfasına gidin</Link>.
            </p>
          )}
          <KitapFormu baslangic={BOS_KITAP_FORMU} dugmeMetni="Kitabı ekle" onKaydet={yeniKitapKaydet} />
        </section>
      )}

      {mesaj && (
        <p className={mesaj.tur === 'basari' ? 'bilgi' : 'sayfa-hata'} role={mesaj.tur === 'basari' ? 'status' : 'alert'}>
          {mesaj.metin}
        </p>
      )}

      {kitaplar.tur === 'yukleniyor' && <Yukleniyor />}
      {kitaplar.tur === 'hata' && <HataMesaji mesaj={kitaplar.mesaj} />}
      {kitaplar.tur === 'basarili' && (
        <>
          {kitaplar.veri.length === 0 ? (
            <p>{sayfa === 1 ? 'Henüz kitap yok.' : 'Bu sayfada kitap yok.'}</p>
          ) : (
            <ul className="panel-liste">
              {kitaplar.veri.map((kitap) => (
                <KitapSatiri
                  key={kitap.id}
                  kitap={kitap}
                  acikIs={acikIs?.kitapId === kitap.id ? acikIs.is : null}
                  islemSuruyor={islemSuruyor}
                  onIsAcKapa={(is) => isAcKapa(kitap.id, is)}
                  onGuncelle={(girdi) => kitabiGuncelle(kitap, girdi)}
                  onSil={() => kitabiSil(kitap)}
                  onNushaEklendi={(nusha) => {
                    setAcikIs(null);
                    setMesaj({ tur: 'basari', metin: nushaEklendiMetni(nusha, kitap.baslik) });
                    listeyiYenile();
                  }}
                />
              ))}
            </ul>
          )}
          {/* Sayfalama: dönen liste 20'den kısaysa son sayfa (katalogla aynı kural) */}
          <nav className="sayfalama" aria-label="Kitap listesi sayfaları">
            <button type="button" disabled={sayfa === 1} onClick={() => sayfayaGit(sayfa - 1)}>
              Önceki
            </button>
            <span>Sayfa {sayfa}</span>
            <button
              type="button"
              disabled={kitaplar.veri.length < SAYFA_BOYUTU}
              onClick={() => sayfayaGit(sayfa + 1)}
            >
              Sonraki
            </button>
          </nav>
        </>
      )}
    </div>
  );
}

interface KitapSatiriProps {
  kitap: KitapListeOgesi;
  acikIs: AcikIs['is'] | null;
  islemSuruyor: boolean;
  onIsAcKapa: (is: AcikIs['is']) => void;
  onGuncelle: (girdi: KitapOlusturGirdisi) => Promise<void>;
  onSil: () => void;
  onNushaEklendi: (nusha: NushaIslemSonucu) => void;
}

// Satır: küçük kapak, ad (kitap sayfasına bağlantı), yazar · yıl · tür, rafta sayısı, üç düğme.
// Düzenle / Nüsha ekle satırın altında formu açar; ikinci basış kapatır.
function KitapSatiri({ kitap, acikIs, islemSuruyor, onIsAcKapa, onGuncelle, onSil, onNushaEklendi }: KitapSatiriProps) {
  const duzenleId = `kitap-duzenle-${kitap.id}`;
  const nushaId = `kitap-nusha-${kitap.id}`;
  return (
    <li className="panel-satir-kapsayici">
      <div className="panel-satir kitap-satiri">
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
          <span className={kitap.raftaSayisi > 0 ? 'rozet rozet-rafta' : 'rozet rozet-oduncte'}>
            Rafta {kitap.raftaSayisi} / {kitap.nushaSayisi}
          </span>
        </div>
        <div className="panel-satir-dugmeler">
          <button
            type="button"
            className="ikincil-dugme"
            aria-expanded={acikIs === 'duzenle'}
            aria-controls={duzenleId}
            disabled={islemSuruyor}
            onClick={() => onIsAcKapa('duzenle')}
          >
            Düzenle
          </button>
          <button
            type="button"
            className="ikincil-dugme"
            aria-expanded={acikIs === 'nusha'}
            aria-controls={nushaId}
            disabled={islemSuruyor}
            onClick={() => onIsAcKapa('nusha')}
          >
            Nüsha ekle
          </button>
          <button type="button" className="tehlikeli" disabled={islemSuruyor} onClick={onSil}>
            Sil
          </button>
        </div>
      </div>

      {acikIs === 'duzenle' && (
        <div id={duzenleId} className="panel-satir-form">
          <KitapFormu
            baslangic={kitapFormAlanlari(kitap)}
            dugmeMetni="Değişiklikleri kaydet"
            onKaydet={onGuncelle}
          />
        </div>
      )}
      {acikIs === 'nusha' && (
        <div id={nushaId} className="panel-satir-form">
          <NushaEkleFormu kitapId={kitap.id} onEklendi={onNushaEklendi} />
        </div>
      )}
    </li>
  );
}

interface NushaEkleFormuProps {
  kitapId: number;
  onEklendi: (nusha: NushaIslemSonucu) => void; // ayrilanOgrenciNo: kitabı bekleyen varsa
}

// Nüsha eklendi mesajı tek yerde (Kitaplar sekmesi ve kitap sayfasındaki "Kitap yönetimi").
// Kitabı bekleyen varsa yeni nüsha ona ayrılmıştır: rafa konmaz, o öğrenci için ayrılır.
export function nushaEklendiMetni(nusha: NushaIslemSonucu, kitapBaslik: string): string {
  const ilk = `${nusha.barkod} nüshası "${kitapBaslik}" kitabına eklendi`;
  return nusha.ayrilanOgrenciNo ? `${ilk}. ${ayirMetni(nusha.ayrilanOgrenciNo)}` : `${ilk} (rafta).`;
}

// Tek kutulu nüsha ekleme formu; hata (ör. 409 "Bu barkod zaten kayıtlı") formun altında.
// "Yakında gelecekler" sekmesindeki "Geldi, rafa ekle" de bunu kullanır.
export function NushaEkleFormu({ kitapId, onEklendi }: NushaEkleFormuProps) {
  const { token, oturumSuresiDoldu } = useOturum();
  const [barkod, setBarkod] = useState('');
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);

  async function gonder(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (gonderiliyor) return; // çift gönderime karşı
    setHata(null);
    if (barkod.trim() === '') {
      setHata('Barkodu yaz.'); // form noValidate: boş kutu burada yakalanır
      return;
    }
    setGonderiliyor(true);
    try {
      onEklendi(await nushaEkle(kitapId, { barkod: barkod.trim() }, token));
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        oturumSuresiDoldu();
        return;
      }
      setHata(hataMetni(e));
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <form className="panel-form nusha-ekle-formu" onSubmit={gonder} noValidate>
      <label>
        Yeni nüshanın barkodu
        <input value={barkod} autoComplete="off" onChange={(e) => setBarkod(e.target.value)} required />
      </label>
      {hata && <p className="hata" role="alert">{hata}</p>}
      <button type="submit" disabled={gonderiliyor}>
        {gonderiliyor ? 'Ekleniyor...' : 'Nüsha ekle'}
      </button>
    </form>
  );
}
