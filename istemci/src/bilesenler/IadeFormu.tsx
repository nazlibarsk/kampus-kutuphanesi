import { useState, type FormEvent } from 'react';
import { useOturum } from '../hooks/useOturum.ts';
import { nushaBarkodlaGetir } from '../api/nushalar.ts';
import { iadeAl, odunclerGetir } from '../api/oduncler.ts';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';

interface IadeFormuProps {
  onDegisti: () => void; // başarılı iadeden sonra paneldeki listeler yeniden çekilsin
}

// İade al formu (ödev Z8). Kütüphaneci kitabın barkodunu yazar:
// 1) barkodla nüsha bulunur, 2) güncel ödünç listesinde o nüshanın AKTİF ödüncü aranır,
// 3) onaydan sonra POST /oduncler/{id}/iade gönderilir.
export function IadeFormu({ onDegisti }: IadeFormuProps) {
  const { token, oturumSuresiDoldu } = useOturum();
  const [barkod, setBarkod] = useState('');
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);
  const [basari, setBasari] = useState<string | null>(null);

  async function gonder(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setGonderiliyor(true);
    setHata(null);
    setBasari(null);
    try {
      const nusha = await nushaBarkodlaGetir(barkod.trim(), token);
      const oduncler = await odunclerGetir(false, token);
      const odunc = oduncler.find((o) => o.nushaId === nusha.id && o.durum === 'aktif');
      if (!odunc) {
        setHata('Bu nüshanın aktif ödüncü yok.');
        return;
      }
      if (!window.confirm(`${odunc.kitapBaslik} (${odunc.barkod}), ${odunc.kullaniciAdi}: iade alınsın mı?`)) {
        return;
      }
      await iadeAl(odunc.id, token);
      setBasari(`${odunc.kitapBaslik} (${odunc.barkod}) iade alındı, nüsha rafta.`);
      setBarkod('');
      onDegisti();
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
    <form className="panel-form" onSubmit={gonder}>
      <label>
        Nüsha barkodu
        <input value={barkod} onChange={(e) => setBarkod(e.target.value)} required />
      </label>
      {hata && <p className="hata" role="alert">{hata}</p>}
      {basari && <p className="basari" role="status">{basari}</p>}
      <button type="submit" disabled={gonderiliyor}>
        {gonderiliyor ? 'İşleniyor...' : 'İade al'}
      </button>
    </form>
  );
}
