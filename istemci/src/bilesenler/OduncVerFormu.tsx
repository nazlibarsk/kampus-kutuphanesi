import { useRef, useState, type FormEvent, type KeyboardEvent } from 'react';
import { useOturum } from '../hooks/useOturum.ts';
import { nushaBarkodlaGetir } from '../api/nushalar.ts';
import { oduncVer } from '../api/oduncler.ts';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';
import { tarihGoster } from '../tarih.ts';
import type { IslemSonucu } from './SonucKarti.tsx';

interface OduncVerFormuProps {
  onBasla: () => void; // yeni işlem başlarken eski sonuç kartı kalksın
  onSonuc: (sonuc: IslemSonucu) => void; // sonuç kartı panelde gösterilir
  onDegisti: () => void; // başarılı ödünçten sonra paneldeki listeler yeniden çekilsin
}

// Ödünç ver formu (ödev §1.7 Adım 5: barkod + üye numarası). Tek düğme, iki istek:
// önce barkodla nüsha bulunur, sonra o nüshanın kimliğiyle POST /oduncler gönderilir.
// Hata mesajları sunucudan gelir ("Nüsha rafta değil", "Ödünç limiti dolu" ...).
// Barkod okuyucu okuduktan sonra Enter gönderir: barkod kutusunda Enter üye numarasına
// geçer (form gönderilmez), üye numarasında Enter formu gönderir.
export function OduncVerFormu({ onBasla, onSonuc, onDegisti }: OduncVerFormuProps) {
  const { token, oturumSuresiDoldu } = useOturum();
  const [barkod, setBarkod] = useState('');
  const [uyeNo, setUyeNo] = useState('');
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const barkodKutusu = useRef<HTMLInputElement>(null);
  const uyeKutusu = useRef<HTMLInputElement>(null);

  function barkodTusu(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Enter') {
      e.preventDefault(); // form gönderilmesin
      uyeKutusu.current?.focus();
    }
  }

  async function gonder(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (gonderiliyor) return; // çift istek gitmesin
    onBasla();
    // Form noValidate: boş barkod ve geçersiz üye numarası burada yakalanır, istek gitmez.
    // Üye numarası karttaki gibi baştaki sıfırlarla da yazılabilir (Number("000002") = 2).
    if (barkod.trim() === '') {
      onSonuc({ tur: 'hata', metin: 'Kitap barkodunu yaz.' });
      return;
    }
    if (!/^[0-9]+$/.test(uyeNo.trim()) || Number(uyeNo) < 1) {
      onSonuc({ tur: 'hata', metin: 'Üye numarası yalnız rakamlardan oluşur (ör. 000002).' });
      return;
    }
    setGonderiliyor(true);
    try {
      const nusha = await nushaBarkodlaGetir(barkod.trim(), token);
      const odunc = await oduncVer({ nushaId: nusha.id, kullaniciId: Number(uyeNo) }, token);
      onSonuc({
        tur: 'basari',
        kitap: { id: odunc.kitapId, baslik: odunc.kitapBaslik },
        baslik: `${odunc.kitapBaslik}, ${odunc.kullaniciAdi} numaralı öğrenciye verildi`,
        alt: `Barkod ${odunc.barkod} · Son iade ${tarihGoster(odunc.sonIadeTarihi)}`,
      });
      // Kutular boşalır, sıradaki kitap için barkod kutusuna dönülür
      setBarkod('');
      setUyeNo('');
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
    <form className="panel-form odunc-ver-formu" onSubmit={gonder} noValidate>
      <label>
        Kitap barkodu
        <input
          ref={barkodKutusu}
          value={barkod}
          placeholder="B011-1"
          autoComplete="off"
          onKeyDown={barkodTusu}
          onChange={(e) => setBarkod(e.target.value)}
          required
        />
      </label>
      <label>
        Üye numarası
        {/* type="text" + inputMode: telefonda sayı klavyesi; tarayıcının sayı kutusu uyarısı çıkmaz */}
        <input
          ref={uyeKutusu}
          type="text"
          inputMode="numeric"
          autoComplete="off"
          placeholder="Karttaki 000002"
          value={uyeNo}
          onChange={(e) => setUyeNo(e.target.value)}
          required
        />
      </label>
      <button type="submit" disabled={gonderiliyor}>
        {gonderiliyor ? 'Veriliyor...' : 'Ödünç ver'}
      </button>
    </form>
  );
}
