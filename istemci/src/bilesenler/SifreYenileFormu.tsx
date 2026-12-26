import { useState, type FormEvent } from 'react';
import { useOturum } from '../hooks/useOturum.ts';
import { geciciSifreKaydet, type GeciciSifreGirdisi } from '../api/auth.ts';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';
import { geciciSifreUret } from '../geciciSifre.ts';
import { OKUL_NO_HATASI, OKUL_NO_IPUCU, OKUL_NO_UZUNLUGU, okulNumarasiGecerliMi } from '../okulNumarasi.ts';

// Şifresini unutan öğrenci kimliğiyle gelir; kütüphaneci numarasını yazar, onaylar.
// Geçici şifreyi tarayıcı üretir ve sunucuya gönderir; sunucu 204 dönünce (kaydedildi)
// şifre öğrenciye söylenmek üzere gösterilir. Sunucu şifreyi hiçbir cevapta geri göndermez.
// Şifre yalnız bu bileşenin state'inde durur (hiçbir yere kaydedilmez); "Tamam, gizle"
// ya da yeni bir işlem onu siler.
export function SifreYenileFormu() {
  const { token, oturumSuresiDoldu } = useOturum();
  const [ogrenciNo, setOgrenciNo] = useState('');
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);
  const [sonuc, setSonuc] = useState<GeciciSifreGirdisi | null>(null);

  async function gonder(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (gonderiliyor) return; // çift gönderime karşı
    setHata(null);
    setSonuc(null);
    const numara = ogrenciNo.trim();
    if (!okulNumarasiGecerliMi(numara)) {
      setHata(OKUL_NO_HATASI);
      return;
    }
    // Geri alınamaz: öğrencinin eski şifresi hemen geçersiz olur.
    if (!window.confirm(`${numara} numaralı öğrencinin şifresi yenilensin mi? Eski şifresi hemen geçersiz olur.`)) {
      return;
    }
    setGonderiliyor(true);
    const girdi = { ogrenciNo: numara, yeniSifre: geciciSifreUret() };
    try {
      await geciciSifreKaydet(girdi, token);
      setSonuc(girdi); // yalnız 204 geldiyse (hata varsa buraya gelinmez)
      setOgrenciNo('');
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        oturumSuresiDoldu();
        return;
      }
      setHata(hataMetni(e)); // ör. 404 "Bu numarayla kayıtlı öğrenci yok"
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <>
      <form className="panel-form" onSubmit={gonder} noValidate>
        <label>
          Öğrenci numarası
          <input
            type="text"
            inputMode="numeric"
            maxLength={OKUL_NO_UZUNLUGU}
            placeholder={OKUL_NO_IPUCU}
            autoComplete="off"
            required
            value={ogrenciNo}
            onChange={(e) => setOgrenciNo(e.target.value)}
          />
        </label>
        {hata && <p className="hata" role="alert">{hata}</p>}
        <button type="submit" disabled={gonderiliyor}>
          {gonderiliyor ? 'Yenileniyor…' : 'Şifre yenile'}
        </button>
      </form>
      {sonuc && (
        <div className="gecici-sifre" role="status">
          <p>{sonuc.ogrenciNo} numaralı öğrencinin geçici şifresi:</p>
          <p className="gecici-sifre-metin">{sonuc.yeniSifre}</p>
          <p>
            <strong>Bu şifre bir daha gösterilmez.</strong> Öğrenciye söyle; girdikten sonra Profilim'den
            şifresini değiştirsin.
          </p>
          <button type="button" className="ikincil-dugme" onClick={() => setSonuc(null)}>
            Tamam, gizle
          </button>
        </div>
      )}
    </>
  );
}
