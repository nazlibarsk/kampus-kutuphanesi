import { useState } from 'react';
import type { FormEvent } from 'react';
import { useVeri } from '../hooks/useVeri.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { HEDEF_EN_AZ, HEDEF_EN_COK, aylikHedefKoy, okumaOzetiGetir } from '../api/okuma.ts';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';
import type { OkumaOzeti, Rozet } from '../tipler.ts';
import { Yukleniyor } from './Yukleniyor.tsx';
import { HataMesaji } from './HataMesaji.tsx';

interface OkumaKartlariProps {
  hataGoster: boolean; // sayfanın üstünde zaten "sunucuya ulaşılamadı" yazıyorsa aynı hata tekrarlanmaz
}

// Hesabım'da (yalnız öğrenci) öğrenci kartının altında iki beyaz kart: "Aralık hedefin" ve
// "Rozetlerin". Tek istek (GET /okuma); kendi yükleniyor/hata durumu var, düşerse sayfanın geri
// kalanı etkilenmez. Hedef kaydedilince sunucunun döndürdüğü güncel özet ekrana konur.
export function OkumaKartlari({ hataGoster }: OkumaKartlariProps) {
  const { token, oturumSuresiDoldu } = useOturum();
  const [guncel, setGuncel] = useState<OkumaOzeti | null>(null); // PUT cevabı

  const veri = useVeri<OkumaOzeti>(async (signal) => {
    try {
      return await okumaOzetiGetir(token, signal);
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) oturumSuresiDoldu();
      throw e;
    }
  }, [token]);

  const ozet = guncel ?? (veri.tur === 'basarili' ? veri.veri : null);

  if (!ozet) {
    if (veri.tur === 'yukleniyor') return <Yukleniyor />;
    if (veri.tur === 'hata' && hataGoster) return <HataMesaji mesaj={veri.mesaj} />;
    return null;
  }

  return (
    <div className="okuma-kartlari">
      <HedefKarti ozet={ozet} onGuncellendi={setGuncel} />
      <RozetKarti rozetler={ozet.rozetler} />
    </div>
  );
}

interface HedefKartiProps {
  ozet: OkumaOzeti;
  onGuncellendi: (ozet: OkumaOzeti) => void;
}

// Yıla bulunma eki, okunuşun son hecesine göre: 2026'da (altı), 2027'de (yedi), 2023'te (üç),
// 2030'da (otuz), 2040'ta (kırk), 2000'de (bin). Ek yalnız son okunan sözcüğe bağlı.
const BIRLER_EKI = ['', "'de", "'de", "'te", "'te", "'te", "'da", "'de", "'de", "'da"]; // bir … dokuz
const ONLAR_EKI = ['', "'da", "'de", "'da", "'ta", "'de", "'ta", "'te", "'de", "'da"]; // on … doksan

function yilda(yil: number): string {
  const birler = yil % 10;
  const onlar = Math.floor(yil / 10) % 10;
  const ek = birler !== 0 ? BIRLER_EKI[birler] : onlar !== 0 ? ONLAR_EKI[onlar] : "'de"; // yüz, bin
  return `${yil}${ek}`;
}

function gunMetni(kalanGun: number): string {
  return kalanGun === 0 ? 'Bugün ayın son günü.' : `Ayın bitmesine ${kalanGun} gün var.`;
}

function HedefKarti({ ozet, onGuncellendi }: HedefKartiProps) {
  const { token, oturumSuresiDoldu } = useOturum();
  const [duzenleniyor, setDuzenleniyor] = useState(false);
  const [deger, setDeger] = useState('');
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [durumMesaji, setDurumMesaji] = useState(''); // ekran okuyucu için, hep yerinde

  const hedef = ozet.aylikHedef;
  const formAcik = hedef === null || duzenleniyor;

  async function kaydet(yeniHedef: number | null) {
    if (gonderiliyor) return;
    setGonderiliyor(true);
    setHata(null);
    try {
      const yeni = await aylikHedefKoy(yeniHedef, token);
      onGuncellendi(yeni);
      setDuzenleniyor(false);
      setDurumMesaji(yeniHedef === null ? 'Hedefin kaldırıldı.' : 'Hedefin kaydedildi.');
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        oturumSuresiDoldu();
      } else {
        setHata(hataMetni(e));
      }
    } finally {
      setGonderiliyor(false);
    }
  }

  function submitEt(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const metin = deger.trim();
    const sayi = Number(metin);
    if (!/^\d+$/.test(metin) || sayi < HEDEF_EN_AZ || sayi > HEDEF_EN_COK) {
      setHata(`Hedef ${HEDEF_EN_AZ} ile ${HEDEF_EN_COK} arasında bir sayı olmalı.`);
      return;
    }
    void kaydet(sayi);
  }

  function degistirAc() {
    setDeger(String(hedef ?? ''));
    setHata(null);
    setDurumMesaji('');
    setDuzenleniyor(true);
  }

  function vazgec() {
    setDuzenleniyor(false);
    setHata(null);
  }

  const kalan = hedef === null ? 0 : Math.max(hedef - ozet.buAyOkunan, 0);
  const yuzde = hedef === null ? 0 : Math.min(100, (ozet.buAyOkunan / hedef) * 100);

  return (
    <section className="kart okuma-karti" aria-labelledby="hedef-baslik">
      <div className="kart-baslik-satiri">
        <h3 id="hedef-baslik">{ozet.ay} hedefin</h3>
        {hedef !== null && !duzenleniyor && (
          <button type="button" className="metin-dugme" onClick={degistirAc}>
            Değiştir
          </button>
        )}
      </div>

      {hedef !== null && !duzenleniyor && (
        <>
          <p className="hedef-sayi">
            {ozet.buAyOkunan} / {hedef} kitap
          </p>
          <div
            className="hedef-cubuk"
            role="progressbar"
            aria-label={`${ozet.ay} hedefi`}
            aria-valuemin={0}
            aria-valuemax={hedef}
            aria-valuenow={Math.min(ozet.buAyOkunan, hedef)}
            aria-valuetext={`${ozet.buAyOkunan} / ${hedef} kitap`}
          >
            <div className="hedef-cubuk-dolu" style={{ width: `${yuzde}%` }} />
          </div>
          <p className="hedef-metin">
            {kalan === 0 ? 'Hedefini tamamladın!' : `Hedefine ${kalan} kitap kaldı. ${gunMetni(ozet.kalanGun)}`}
          </p>
        </>
      )}

      {formAcik && (
        <form className="hedef-formu" onSubmit={submitEt} noValidate>
          {hedef === null && (
            <p className="hedef-metin">
              Kendine bir hedef koy. Bu ay {ozet.buAyOkunan} kitap okudun. {gunMetni(ozet.kalanGun)}
            </p>
          )}
          <div className="hedef-formu-satir">
            <label>
              Ayda kaç kitap?
              <input
                type="number"
                inputMode="numeric"
                min={HEDEF_EN_AZ}
                max={HEDEF_EN_COK}
                value={deger}
                onChange={(e) => setDeger(e.target.value)}
                aria-invalid={hata !== null}
                aria-describedby="hedef-ipucu"
                autoFocus={duzenleniyor}
              />
            </label>
            <button type="submit" className="dolu-dugme" disabled={gonderiliyor}>
              {duzenleniyor ? 'Kaydet' : 'Hedef koy'}
            </button>
          </div>
          <span id="hedef-ipucu" className="alan-ipucu">
            {HEDEF_EN_AZ} ile {HEDEF_EN_COK} arası, her ay geçerli
          </span>
          {hata && (
            <p className="hata" role="alert">
              {hata}
            </p>
          )}
          {duzenleniyor && (
            <div className="hedef-formu-islem">
              <button type="button" className="ikincil-dugme" onClick={vazgec} disabled={gonderiliyor}>
                Vazgeç
              </button>
              <button type="button" className="metin-dugme" onClick={() => kaydet(null)} disabled={gonderiliyor}>
                Hedefi kaldır
              </button>
            </div>
          )}
        </form>
      )}

      {/* Yıllık toplam: hedef olsa da olmasa da görünür (sunucu: bu takvim yılında alınan farklı kitap) */}
      <div className="yil-toplami">
        {ozet.buYilOkunan === 0 ? (
          <span>Bu yıl henüz kitap okumadın.</span>
        ) : (
          <>
            <span>{yilda(ozet.yil)} okuduğun</span>
            <strong>{ozet.buYilOkunan} kitap</strong>
          </>
        )}
      </div>
      <p className="ekran-okuyucu" role="status">
        {durumMesaji}
      </p>
    </section>
  );
}

// Rozet koduna göre: kazanılınca açıklama, kazanılmadıysa ilerleme metni, renk ve simge.
const ROZET_BILGISI: Record<string, { kazanildi: string; birim: string; renk: string; simge: 'kitap' | 'saat' | 'pusula' | 'liste' }> = {
  ilk_kitap: { kazanildi: 'İlk kitabını aldın', birim: 'kitap', renk: '#1F4E79', simge: 'kitap' },
  zamaninda: { kazanildi: '3 kitabı geciktirmedin', birim: 'zamanında iade', renk: '#1E6B43', simge: 'saat' },
  tur_gezgini: { kazanildi: '3 farklı türden okudun', birim: 'farklı tür', renk: '#8A4B0F', simge: 'pusula' },
  kitap_kurdu: { kazanildi: '10 farklı kitap okudun', birim: 'farklı kitap', renk: '#5B3B8C', simge: 'liste' },
};

function RozetSimgesi({ simge }: { simge: 'kitap' | 'saat' | 'pusula' | 'liste' }) {
  return (
    <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" strokeWidth="2"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
      {simge === 'kitap' && (
        <>
          <path d="M3 5h6a3 3 0 0 1 3 3v12a2 2 0 0 0-2-2H3z" />
          <path d="M21 5h-6a3 3 0 0 0-3 3v12a2 2 0 0 1 2-2h7z" />
        </>
      )}
      {simge === 'saat' && (
        <>
          <circle cx="12" cy="12" r="9" />
          <path d="M12 7v5l3 2" />
        </>
      )}
      {simge === 'pusula' && (
        <>
          <circle cx="12" cy="12" r="9" />
          <path d="M15.5 8.5l-2 5-5 2 2-5z" />
        </>
      )}
      {simge === 'liste' && (
        <>
          <path d="M9 6h11M9 12h11M9 18h11" />
          <path d="M4.5 6h.01M4.5 12h.01M4.5 18h.01" strokeWidth="3" />
        </>
      )}
    </svg>
  );
}

function RozetKarti({ rozetler }: { rozetler: Rozet[] }) {
  const kazanilan = rozetler.filter((r) => r.kazanildi).length;
  return (
    <section className="kart okuma-karti" aria-labelledby="rozet-baslik">
      <div className="kart-baslik-satiri">
        <h3 id="rozet-baslik">Rozetlerin</h3>
        <span className="rozet-sayisi">
          {kazanilan} / {rozetler.length}
          <span className="ekran-okuyucu"> rozet kazandın</span>
        </span>
      </div>
      <ul className="rozet-listesi">
        {rozetler.map((rozet) => {
          const bilgi = ROZET_BILGISI[rozet.kod];
          return (
            <li key={rozet.kod} className={rozet.kazanildi ? 'rozet-ogesi kazanildi' : 'rozet-ogesi'}>
              <span
                className="rozet-daire"
                style={rozet.kazanildi && bilgi ? { backgroundColor: bilgi.renk } : undefined}
              >
                <RozetSimgesi simge={bilgi?.simge ?? 'kitap'} />
              </span>
              <span className="rozet-yazi">
                <strong>{rozet.ad}</strong>
                {/* Durum yalnız renkle anlatılmaz: görünür metin farklı, ekran okuyucuya da söylenir */}
                <span className="ekran-okuyucu">{rozet.kazanildi ? ', kazanıldı: ' : ', henüz kazanılmadı: '}</span>
                <span className="satir-alt">
                  {rozet.kazanildi
                    ? (bilgi?.kazanildi ?? 'Kazanıldı')
                    : `${rozet.sayi} / ${rozet.gereken} ${bilgi?.birim ?? ''}`.trim()}
                </span>
              </span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
