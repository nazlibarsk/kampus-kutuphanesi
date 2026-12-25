import { useState, type FormEvent } from 'react';
import { useOturum } from '../hooks/useOturum.ts';
import { nushaBarkodlaGetir } from '../api/nushalar.ts';
import { oduncVer } from '../api/oduncler.ts';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';
import { tarihGoster } from '../tarih.ts';

interface OduncVerFormuProps {
  onDegisti: () => void; // başarılı ödünçten sonra paneldeki listeler yeniden çekilsin
}

// Ödünç ver formu (ödev §1.7 Adım 5: barkod + üye numarası). Tek düğme, iki istek:
// önce barkodla nüsha bulunur, sonra o nüshanın kimliğiyle POST /oduncler gönderilir.
// Hata mesajları sunucudan gelir ("Nüsha rafta değil", "Ödünç limiti dolu" ...).
export function OduncVerFormu({ onDegisti }: OduncVerFormuProps) {
  const { token, oturumSuresiDoldu } = useOturum();
  const [barkod, setBarkod] = useState('');
  const [uyeNo, setUyeNo] = useState('');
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
      const odunc = await oduncVer({ nushaId: nusha.id, kullaniciId: Number(uyeNo) }, token);
      setBasari(
        `${odunc.kitapBaslik} (${odunc.barkod}) ${odunc.kullaniciAdi} numaralı öğrenciye verildi. ` +
          `Son iade: ${tarihGoster(odunc.sonIadeTarihi)}.`,
      );
      setBarkod(''); // üye no kalır: aynı üyeye birden çok kitap verilebilir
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
      <label>
        Üye numarası
        <input
          type="number"
          min="1"
          value={uyeNo}
          onChange={(e) => setUyeNo(e.target.value)}
          required
        />
      </label>
      {hata && <p className="hata" role="alert">{hata}</p>}
      {basari && <p className="basari" role="status">{basari}</p>}
      <button type="submit" disabled={gonderiliyor}>
        {gonderiliyor ? 'Veriliyor...' : 'Ödünç ver'}
      </button>
    </form>
  );
}
