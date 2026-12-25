import { useRef, useState, type FormEvent } from 'react';
import { useOturum } from '../hooks/useOturum.ts';
import { nushaBarkodlaGetir } from '../api/nushalar.ts';
import { iadeAl, odunclerGetir } from '../api/oduncler.ts';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';
import type { IslemSonucu } from './SonucKarti.tsx';

interface IadeFormuProps {
  onBasla: () => void; // yeni işlem başlarken eski sonuç kartı kalksın
  onSonuc: (sonuc: IslemSonucu) => void; // sonuç kartı panelde gösterilir
  onDegisti: () => void; // başarılı iadeden sonra paneldeki listeler yeniden çekilsin
}

// İade al formu (ödev Z8). Kütüphaneci kitabın barkodunu yazar (ya da okutur; okuyucunun
// gönderdiği Enter tek kutulu formu gönderir):
// 1) barkodla nüsha bulunur, 2) güncel ödünç listesinde o nüshanın AKTİF ödüncü aranır,
// 3) onaydan sonra POST /oduncler/{id}/iade gönderilir.
export function IadeFormu({ onBasla, onSonuc, onDegisti }: IadeFormuProps) {
  const { token, oturumSuresiDoldu } = useOturum();
  const [barkod, setBarkod] = useState('');
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const barkodKutusu = useRef<HTMLInputElement>(null);

  async function gonder(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (gonderiliyor) return; // çift istek gitmesin
    setGonderiliyor(true);
    onBasla();
    try {
      const nusha = await nushaBarkodlaGetir(barkod.trim(), token);
      const oduncler = await odunclerGetir(false, token);
      const odunc = oduncler.find((o) => o.nushaId === nusha.id && o.durum === 'aktif');
      if (!odunc) {
        onSonuc({ tur: 'hata', metin: 'Bu nüshanın aktif ödüncü yok.' });
        return;
      }
      if (!window.confirm(`${odunc.kitapBaslik} (${odunc.barkod}), ${odunc.kullaniciAdi}: iade alınsın mı?`)) {
        return;
      }
      await iadeAl(odunc.id, token);
      onSonuc({
        tur: 'basari',
        kitap: { id: odunc.kitapId, baslik: odunc.kitapBaslik },
        baslik: `${odunc.kitapBaslik} iade alındı, nüsha rafta`,
        alt: `Barkod ${odunc.barkod} · ${odunc.kullaniciAdi} numaralı öğrenciden`,
      });
      setBarkod('');
      barkodKutusu.current?.focus();
      onDegisti();
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        oturumSuresiDoldu();
        return;
      }
      onSonuc({ tur: 'hata', metin: hataMetni(e) });
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <form className="panel-form" onSubmit={gonder}>
      <label>
        Kitap barkodu
        <input
          ref={barkodKutusu}
          value={barkod}
          placeholder="B010-1"
          autoComplete="off"
          onChange={(e) => setBarkod(e.target.value)}
          required
        />
      </label>
      <button type="submit" disabled={gonderiliyor}>
        {gonderiliyor ? 'İşleniyor...' : 'İade al'}
      </button>
    </form>
  );
}
