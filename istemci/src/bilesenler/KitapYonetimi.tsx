import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import { kitapGuncelle, kitapSil, nushaEkle, type KitapOlusturGirdisi } from '../api/kitaplar.ts';
import { nushaGuncelle, nushaSil } from '../api/nushalar.ts';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';
import type { KitapDetay, Nusha, NushaDurumu } from '../tipler.ts';
import { KitapFormu, kitapFormAlanlari } from './KitapFormu.tsx';
import { nushaEklendiMetni } from './PanelKitaplari.tsx';
import { ayirMetni } from './SonucKarti.tsx';

const DURUM_ETIKETI: Record<NushaDurumu, string> = {
  rafta: 'Rafta',
  oduncte: 'Ödünçte',
  kayip: 'Kayıp',
};

const OTURUM_DOLDU = 'Oturumunun süresi doldu, tekrar giriş yap.';

export interface Mesaj {
  tur: 'basari' | 'hata';
  metin: string;
}

interface KitapYonetimiProps {
  kitap: KitapDetay;
  katalogAdresi: string; // kitap silinince dönülecek adres
  onMesaj: (mesaj: Mesaj) => void; // mesaj detay sayfasında tutulur, yeniden çekmede kaybolmaz
  onDegisti: () => void; // başarılı işlemden sonra kitap yeniden çekilir
}

// Kitap detayında YALNIZ kütüphaneciye görünen kutu (ödev §1.1: kitap ve nüsha
// ekler, düzenler, siler). Kitabı düzenle / sil, nüsha ekle, nüsha başına
// "Barkodu düzelt" / "Kayıp yap" / "Rafa koy" / "Sil". Barkod her nüshada düzeltilir (ödünç ve
// ayırma nüsha kimliğine bağlı, aynen kalır); ödünçteki nüshanın öteki düğmeleri kapalı (sunucu da 409).
export function KitapYonetimi({ kitap, katalogAdresi, onMesaj, onDegisti }: KitapYonetimiProps) {
  const { token, oturumSuresiDoldu } = useOturum();
  const navigate = useNavigate();
  const [duzenleniyor, setDuzenleniyor] = useState(false);
  const [islemSuruyor, setIslemSuruyor] = useState(false); // bir işlem sürerken düğmeler kapalı
  const [barkod, setBarkod] = useState('');
  const [nushaHatasi, setNushaHatasi] = useState<string | null>(null);
  // Barkodu düzeltilen nüsha (aynı anda tek satır), kutudaki yeni barkod ve hatası.
  const [duzeltilenId, setDuzeltilenId] = useState<number | null>(null);
  const [yeniBarkod, setYeniBarkod] = useState('');
  const [barkodHatasi, setBarkodHatasi] = useState<string | null>(null);

  // Ortak hata işleme: 401 → oturum süresi doldu (kutu kaybolur, mesaj sayfada kalır);
  // diğerleri → sunucunun mesajı (ör. 409 "Nüsha ödünçte, önce iade alınmalı").
  function hatayiGoster(e: unknown) {
    if (e instanceof ApiHatasi && e.status === 401) {
      oturumSuresiDoldu();
      onMesaj({ tur: 'hata', metin: OTURUM_DOLDU });
      return;
    }
    onMesaj({ tur: 'hata', metin: hataMetni(e) });
  }

  // Düzenleme formu: hata fırlatırsa KitapFormu kendi içinde gösterir.
  async function kitabiKaydet(girdi: KitapOlusturGirdisi) {
    try {
      await kitapGuncelle(kitap.id, girdi, token);
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        onMesaj({ tur: 'hata', metin: OTURUM_DOLDU });
      }
      throw e;
    }
    setDuzenleniyor(false);
    onMesaj({ tur: 'basari', metin: 'Kitap bilgileri güncellendi.' });
    onDegisti();
  }

  async function kitabiSil() {
    if (!window.confirm(`"${kitap.baslik}" ve tüm nüshaları silinsin mi? Bu işlem geri alınamaz.`)) {
      return;
    }
    setIslemSuruyor(true);
    try {
      await kitapSil(kitap.id, token);
      navigate(katalogAdresi, { state: { bilgi: `"${kitap.baslik}" silindi.` } });
    } catch (e) {
      hatayiGoster(e); // ör. 409 "Bu kitabın ödünçteki nüshası var, silinemez"
      setIslemSuruyor(false);
    }
  }

  async function nushaEkleGonder(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setNushaHatasi(null);
    if (barkod.trim() === '') {
      setNushaHatasi('Barkodu yaz.'); // form noValidate: boş kutu burada yakalanır
      return;
    }
    setIslemSuruyor(true);
    try {
      const nusha = await nushaEkle(kitap.id, { barkod: barkod.trim() }, token);
      setBarkod('');
      onMesaj({ tur: 'basari', metin: nushaEklendiMetni(nusha, kitap.baslik) });
      onDegisti();
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        hatayiGoster(e);
      } else {
        setNushaHatasi(hataMetni(e)); // ör. 409 "Bu barkod zaten kayıtlı": formun altında
      }
    } finally {
      setIslemSuruyor(false);
    }
  }

  // Barkodu düzelt (geri alınabilir, onay sorulmaz). Hata (409 "Bu barkod zaten kayıtlı",
  // 422) kutunun altında; kutu açık kalır.
  function barkodDuzeltmeyiAc(nusha: Nusha) {
    setDuzeltilenId(nusha.id);
    setYeniBarkod(nusha.barkod);
    setBarkodHatasi(null);
  }

  async function barkoduKaydet(e: FormEvent<HTMLFormElement>, nusha: Nusha) {
    e.preventDefault();
    const temiz = yeniBarkod.trim();
    if (temiz === '') {
      setBarkodHatasi('Barkodu yaz.');
      return;
    }
    setIslemSuruyor(true);
    setBarkodHatasi(null);
    try {
      const sonuc = await nushaGuncelle(nusha.id, { barkod: temiz }, token);
      setDuzeltilenId(null);
      // Ödünçteki ya da ayrılmış nüshada kayıt aynen kalır; öğrenci ekranında yeni barkodu görür.
      const ek = nusha.durum === 'oduncte' || nusha.ayrildi ? " Öğrenci Hesabım'da yeni barkodu görür." : '';
      // Sunucu boşluğu siler, harfi büyütür: "b006-1" yazılırsa barkod aynı kalır.
      onMesaj({
        tur: 'basari',
        metin:
          sonuc.barkod === nusha.barkod
            ? `${nusha.barkod} barkodu değişmedi.`
            : `${nusha.barkod} barkodu ${sonuc.barkod} olarak düzeltildi.${ek}`,
      });
      onDegisti();
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        hatayiGoster(e);
      } else {
        setBarkodHatasi(hataMetni(e));
      }
    } finally {
      setIslemSuruyor(false);
    }
  }

  // Kayıp yap ↔ Rafa koy (geri alınabilir, onay sorulmaz).
  // Kayıp: nüsha birine ayrılmışsa sunucu o rezervasyonu sıradaki yerine (bekliyor) döndürür;
  // kitabın boş bir nüshası varsa onu sıradakine ayırır (ayrilanOgrenciNo + ayrilanBarkod).
  // Rafa koy: kitabı bekleyen varsa nüsha ona ayrılır; kütüphaneci rafa koymaz, ayırır.
  async function durumDegistir(nusha: Nusha) {
    const yeniDurum = nusha.durum === 'kayip' ? 'rafta' : 'kayip';
    setIslemSuruyor(true);
    try {
      const sonuc = await nushaGuncelle(nusha.id, { durum: yeniDurum }, token);
      let metin: string;
      if (yeniDurum === 'kayip') {
        if (sonuc.ayrilanOgrenciNo && sonuc.ayrilanBarkod) {
          // Barkoda Türkçe ek ("'yi") getirmek barkodun son harfine göre değişir; "nüshasını" hep doğru.
          metin = `${nusha.barkod} kayıp. ${sonuc.ayrilanBarkod} nüshasını ${sonuc.ayrilanOgrenciNo} için ayır.`;
        } else if (nusha.ayrildi) {
          metin = `${nusha.barkod} kayıp olarak işaretlendi. Ayrıldığı öğrenci sıradaki yerine döndü.`;
        } else {
          metin = `${nusha.barkod} kayıp olarak işaretlendi.`;
        }
      } else {
        metin = sonuc.ayrilanOgrenciNo
          ? `${nusha.barkod} bulundu. ${ayirMetni(sonuc.ayrilanOgrenciNo)}`
          : `${nusha.barkod} rafa kondu.`;
      }
      onMesaj({ tur: 'basari', metin });
      onDegisti();
    } catch (e) {
      hatayiGoster(e);
    } finally {
      setIslemSuruyor(false);
    }
  }

  async function nushayiSil(nusha: Nusha) {
    if (!window.confirm(`${nusha.barkod} nüshası silinsin mi? Bu işlem geri alınamaz.`)) {
      return;
    }
    setIslemSuruyor(true);
    try {
      await nushaSil(nusha.id, token);
      onMesaj({ tur: 'basari', metin: `${nusha.barkod} nüshası silindi.` });
      onDegisti();
    } catch (e) {
      hatayiGoster(e);
    } finally {
      setIslemSuruyor(false);
    }
  }

  return (
    <div className="kitap-yonetimi">
      <h3>Kitap yönetimi</h3>

      {duzenleniyor ? (
        <>
          <KitapFormu
            baslangic={kitapFormAlanlari(kitap)}
            dugmeMetni="Değişiklikleri kaydet"
            onKaydet={kitabiKaydet}
            beklenenTarihSor={kitap.beklenenTarih !== null} // yakında kitabın tarihi buradan da değişir
          />
          <p>
            <button type="button" className="ikincil" onClick={() => setDuzenleniyor(false)}>
              Vazgeç
            </button>
          </p>
        </>
      ) : (
        <p className="yonetim-dugmeleri">
          <button type="button" disabled={islemSuruyor} onClick={() => setDuzenleniyor(true)}>
            Kitabı düzenle
          </button>
          <button type="button" className="tehlikeli" disabled={islemSuruyor} onClick={kitabiSil}>
            Kitabı sil
          </button>
        </p>
      )}

      <h4>Nüsha ekle</h4>
      <form className="panel-form" onSubmit={nushaEkleGonder} noValidate>
        <label>
          Barkod
          <input value={barkod} onChange={(e) => setBarkod(e.target.value)} required />
        </label>
        {nushaHatasi && <p className="hata" role="alert">{nushaHatasi}</p>}
        <button type="submit" disabled={islemSuruyor}>
          Nüsha ekle
        </button>
      </form>

      <h4>Nüshalar</h4>
      {kitap.nushalar.length === 0 ? (
        <p>Bu kitabın henüz nüshası yok.</p>
      ) : (
        <div className="tablo-kaydirma">
          <table className="liste-tablosu">
            <thead>
              <tr>
                <th scope="col">Barkod</th>
                <th scope="col">Durum</th>
                <th scope="col">İşlem</th>
              </tr>
            </thead>
            <tbody>
              {kitap.nushalar.map((nusha) => {
                const oduncte = nusha.durum === 'oduncte';
                const duzeltiliyor = duzeltilenId === nusha.id;
                return (
                  <tr key={nusha.id}>
                    <td>
                      {duzeltiliyor ? (
                        <form className="panel-form barkod-duzelt" onSubmit={(e) => barkoduKaydet(e, nusha)} noValidate>
                          <label>
                            Yeni barkod
                            <input
                              value={yeniBarkod}
                              onChange={(e) => setYeniBarkod(e.target.value)}
                              autoFocus
                              aria-invalid={barkodHatasi !== null}
                            />
                          </label>
                          {barkodHatasi && <p className="hata" role="alert">{barkodHatasi}</p>}
                          <div className="barkod-duzelt-dugmeler">
                            <button type="submit" disabled={islemSuruyor}>Kaydet</button>
                            <button type="button" className="ikincil" onClick={() => setDuzeltilenId(null)}>
                              Vazgeç
                            </button>
                          </div>
                        </form>
                      ) : (
                        nusha.barkod
                      )}
                    </td>
                    <td>
                      <span className={`rozet rozet-${nusha.durum}`}>{DURUM_ETIKETI[nusha.durum]}</span>
                      {nusha.ayrildi && <span className="rozet rozet-ayrildi">Ayrıldı</span>}
                    </td>
                    <td>
                      <div className="yonetim-dugmeleri">
                        <button
                          type="button"
                          className="ikincil"
                          disabled={islemSuruyor || duzeltiliyor}
                          onClick={() => barkodDuzeltmeyiAc(nusha)}
                        >
                          Barkodu düzelt
                        </button>
                        <button
                          type="button"
                          className="ikincil"
                          disabled={islemSuruyor || oduncte}
                          onClick={() => durumDegistir(nusha)}
                        >
                          {nusha.durum === 'kayip' ? 'Rafa koy' : 'Kayıp yap'}
                        </button>
                        <button
                          type="button"
                          disabled={islemSuruyor || oduncte}
                          onClick={() => nushayiSil(nusha)}
                        >
                          Sil
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      {kitap.nushalar.some((nusha) => nusha.durum === 'oduncte') && (
        <p>Ödünçteki nüshanın yalnız barkodu düzeltilir; kayıp yapmak ve silmek için önce iade alınmalı.</p>
      )}
      {kitap.nushalar.length > 0 && (
        <p>Ödünç ya da rezervasyon geçmişi olan nüsha silinemez; kayıp olarak işaretlenir.</p>
      )}
    </div>
  );
}
