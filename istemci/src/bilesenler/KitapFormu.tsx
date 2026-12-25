import { useState, type FormEvent } from 'react';
import { useOturum } from '../hooks/useOturum.ts';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';
import type { KitapOlusturGirdisi } from '../api/kitaplar.ts';
import { KATEGORILER } from '../kategoriler.ts';

// Form alanları metin olarak tutulur (input value her zaman metindir);
// yayın yılı gönderirken sayıya çevrilir.
export interface KitapFormAlanlari {
  baslik: string;
  yazar: string;
  isbn: string;
  yayinYili: string;
  kategori: string;
}

export const BOS_KITAP_FORMU: KitapFormAlanlari = {
  baslik: '',
  yazar: '',
  isbn: '',
  yayinYili: '',
  kategori: '',
};

interface KitapFormuProps {
  baslangic: KitapFormAlanlari; // ekleme: boş form; düzenleme (2. bölüm): kitabın bilgileri
  dugmeMetni: string;
  onKaydet: (girdi: KitapOlusturGirdisi) => Promise<void>; // hata fırlatırsa form gösterir
}

// Kitap ekleme ve düzenleme için ORTAK form. Kaydetme işini çağıran verir (onKaydet);
// form yalnız alanları, "gönderiliyor" durumunu ve hata mesajını yönetir.
// Başarıdan sonra alanlar baslangic'a döner (ekleme formu böylece temizlenir).
export function KitapFormu({ baslangic, dugmeMetni, onKaydet }: KitapFormuProps) {
  const { oturumSuresiDoldu } = useOturum();
  const [alanlar, setAlanlar] = useState<KitapFormAlanlari>(baslangic);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);

  // Kategori KATEGORILER'den seçilir; kitabın kategorisi listede yoksa
  // (ör. /docs'tan eklenmiş) seçenek olarak eklenir, böylece kaybolmaz.
  const kategoriler =
    baslangic.kategori && !KATEGORILER.includes(baslangic.kategori)
      ? [...KATEGORILER, baslangic.kategori]
      : KATEGORILER;

  function alanDegistir(alan: keyof KitapFormAlanlari, deger: string) {
    setAlanlar({ ...alanlar, [alan]: deger }); // state yerinde değişmez, yeni nesne
  }

  async function gonder(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setGonderiliyor(true);
    setHata(null);
    try {
      await onKaydet({
        baslik: alanlar.baslik.trim(),
        yazar: alanlar.yazar.trim(),
        isbn: alanlar.isbn.trim(),
        yayinYili: Number(alanlar.yayinYili),
        kategori: alanlar.kategori,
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
    <form className="panel-form kitap-formu" onSubmit={gonder}>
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
      {hata && <p className="hata" role="alert">{hata}</p>}
      <button type="submit" disabled={gonderiliyor}>
        {gonderiliyor ? 'Kaydediliyor...' : dugmeMetni}
      </button>
    </form>
  );
}
