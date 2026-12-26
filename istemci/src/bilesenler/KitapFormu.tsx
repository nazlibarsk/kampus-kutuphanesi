import { useId, useState, type FormEvent } from 'react';
import { useOturum } from '../hooks/useOturum.ts';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';
import type { KitapOlusturGirdisi } from '../api/kitaplar.ts';
import { KATEGORILER } from '../kategoriler.ts';
import { bugunMetni } from '../tarih.ts';
import type { Kitap } from '../tipler.ts';

// Form alanları metin olarak tutulur (input value her zaman metindir);
// yayın yılı gönderirken sayıya çevrilir.
export interface KitapFormAlanlari {
  baslik: string;
  yazar: string;
  isbn: string;
  yayinYili: string;
  kategori: string;
  ozet: string; // boşsa sunucuya null gider
  // "YYYY-AA-GG" ya da '' (null gider). Kutusu yalnız "Yakında gelecekler" formunda görünür;
  // öteki formlarda kitabın değeri olduğu gibi geri gönderilir (PUT tam değiştirir).
  beklenenTarih: string;
}

// Sunucudaki sınırla aynı (KitapOlustur.ozet max_length=2000)
const OZET_SINIRI = 2000;

export const BOS_KITAP_FORMU: KitapFormAlanlari = {
  baslik: '',
  yazar: '',
  isbn: '',
  yayinYili: '',
  kategori: '',
  ozet: '',
  beklenenTarih: '',
};

// Bir kitabın bilgileri forma (düzenleme formlarının başlangıcı)
export function kitapFormAlanlari(kitap: Kitap): KitapFormAlanlari {
  return {
    baslik: kitap.baslik,
    yazar: kitap.yazar,
    isbn: kitap.isbn,
    yayinYili: String(kitap.yayinYili),
    kategori: kitap.kategori,
    ozet: kitap.ozet ?? '',
    beklenenTarih: kitap.beklenenTarih ?? '',
  };
}

interface KitapFormuProps {
  baslangic: KitapFormAlanlari; // ekleme: boş form; düzenleme (2. bölüm): kitabın bilgileri
  dugmeMetni: string;
  onKaydet: (girdi: KitapOlusturGirdisi) => Promise<void>; // hata fırlatırsa form gösterir
  beklenenTarihSor?: boolean; // "Yakında gelecekler": "Beklenen tarih" kutusu (zorunlu)
}

// Kitap ekleme ve düzenleme için ORTAK form. Kaydetme işini çağıran verir (onKaydet);
// form yalnız alanları, "gönderiliyor" durumunu ve hata mesajını yönetir.
// Başarıdan sonra alanlar baslangic'a döner (ekleme formu böylece temizlenir).
export function KitapFormu({ baslangic, dugmeMetni, onKaydet, beklenenTarihSor = false }: KitapFormuProps) {
  const { oturumSuresiDoldu } = useOturum();
  const [alanlar, setAlanlar] = useState<KitapFormAlanlari>(baslangic);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);
  const bugun = bugunMetni();
  // Bugün ya da sonrası (sunucu öncesini 422 yapar). Tarihi geçmiş kitap düzenlenirken eski tarih
  // değiştirilmeden kaydedilebilsin diye en küçük değer o tarih olur.
  const enKucukTarih =
    baslangic.beklenenTarih !== '' && baslangic.beklenenTarih < bugun ? baslangic.beklenenTarih : bugun;
  // Aynı sayfada iki form açık olabilir (yeni kitap + bir satırın düzenlemesi): id her formda ayrı.
  const ozetKalanId = useId();

  // Kategori KATEGORILER'den seçilir; kitabın kategorisi listede yoksa
  // (ör. /docs'tan eklenmiş) seçenek olarak eklenir, böylece kaybolmaz.
  const kategoriler =
    baslangic.kategori && !KATEGORILER.includes(baslangic.kategori)
      ? [...KATEGORILER, baslangic.kategori]
      : KATEGORILER;

  function alanDegistir(alan: keyof KitapFormAlanlari, deger: string) {
    setAlanlar({ ...alanlar, [alan]: deger }); // state yerinde değişmez, yeni nesne
  }

  // Form noValidate: tarayıcının kendi uyarıları yerine Türkçe mesaj (ilk eksik alan söylenir).
  function eksikAlanMesaji(): string | null {
    if (alanlar.baslik.trim() === '') return 'Başlığı yaz.';
    if (alanlar.yazar.trim() === '') return 'Yazarı yaz.';
    if (alanlar.isbn.trim() === '') return "ISBN'i yaz.";
    const yil = Number(alanlar.yayinYili);
    if (!Number.isInteger(yil) || yil < 1) return 'Yayın yılını tam sayı olarak yaz (ör. 1985).';
    if (alanlar.kategori === '') return 'Kategoriyi seç.';
    if (beklenenTarihSor) {
      if (alanlar.beklenenTarih === '') return 'Beklenen tarihi seç.';
      if (alanlar.beklenenTarih < enKucukTarih) return 'Beklenen tarih bugünden önce olamaz.';
    }
    return null;
  }

  async function gonder(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (gonderiliyor) return; // çift gönderime karşı
    const eksik = eksikAlanMesaji();
    setHata(eksik);
    if (eksik) return;
    setGonderiliyor(true);
    try {
      await onKaydet({
        baslik: alanlar.baslik.trim(),
        yazar: alanlar.yazar.trim(),
        isbn: alanlar.isbn.trim(),
        yayinYili: Number(alanlar.yayinYili),
        kategori: alanlar.kategori,
        ozet: alanlar.ozet.trim() === '' ? null : alanlar.ozet.trim(),
        beklenenTarih: alanlar.beklenenTarih === '' ? null : alanlar.beklenenTarih,
      });
      setAlanlar(baslangic);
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
    <form className="panel-form kitap-formu" onSubmit={gonder} noValidate>
      <label>
        Başlık
        <input value={alanlar.baslik} onChange={(e) => alanDegistir('baslik', e.target.value)} required />
      </label>
      <label>
        Yazar
        <input value={alanlar.yazar} onChange={(e) => alanDegistir('yazar', e.target.value)} required />
      </label>
      <label>
        ISBN
        <input value={alanlar.isbn} onChange={(e) => alanDegistir('isbn', e.target.value)} required />
      </label>
      <label>
        Yayın yılı
        <input
          type="number"
          min="1"
          value={alanlar.yayinYili}
          onChange={(e) => alanDegistir('yayinYili', e.target.value)}
          required
        />
      </label>
      <label>
        Kategori
        <select
          value={alanlar.kategori}
          onChange={(e) => alanDegistir('kategori', e.target.value)}
          required
        >
          <option value="">Kategori seçin</option>
          {kategoriler.map((kategori) => (
            <option key={kategori} value={kategori}>
              {kategori}
            </option>
          ))}
        </select>
      </label>
      {beklenenTarihSor && (
        <label>
          Beklenen tarih
          <input
            type="date"
            min={enKucukTarih}
            value={alanlar.beklenenTarih}
            onChange={(e) => alanDegistir('beklenenTarih', e.target.value)}
            required
          />
        </label>
      )}
      <label className="ozet-alani">
        Özet (isteğe bağlı)
        <textarea
          rows={6}
          maxLength={OZET_SINIRI}
          value={alanlar.ozet}
          onChange={(e) => alanDegistir('ozet', e.target.value)}
          aria-describedby={ozetKalanId}
        />
        <span id={ozetKalanId} className="ozet-kalan">
          {OZET_SINIRI - alanlar.ozet.length} karakter kaldı. Paragrafları boş satırla ayırın.
        </span>
      </label>
      {hata && <p className="hata" role="alert">{hata}</p>}
      <button type="submit" disabled={gonderiliyor}>
        {gonderiliyor ? 'Kaydediliyor...' : dugmeMetni}
      </button>
    </form>
  );
}
