import { useState, type ReactNode } from 'react';
import { Link, useLocation, useParams } from 'react-router';
import { useVeri } from '../hooks/useVeri.ts';
import { bugunMetni, tarihGoster } from '../tarih.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { profilEksikMi, useProfil } from '../hooks/useProfil.ts';
import { kitapGetir } from '../api/kitaplar.ts';
import { benimRezervasyonlarimiGetir, rezervasyonYap } from '../api/rezervasyonlar.ts';
import { ODUNC_LIMITI, benimOdunclerimiGetir } from '../api/oduncler.ts';
import { ApiHatasi } from '../api/istemci.ts';
import type { KitapDetay, NushaDurumu, Odunc, Rezervasyon } from '../tipler.ts';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { KitapKapagi } from '../bilesenler/KitapKapagi.tsx';
import { KitapYonetimi, type Mesaj } from '../bilesenler/KitapYonetimi.tsx';

const DURUM_ETIKETI: Record<NushaDurumu, string> = {
  rafta: 'Rafta',
  oduncte: 'Ödünçte',
  kayip: 'Kayıp',
};

// KitapKarti'nın bıraktığı katalog adresi; yoksa (adres doğrudan açıldıysa) ya da
// beklenmeyen bir değerse kataloğun başı. Yalnız '/' ya da '/?…' kabul edilir.
function katalogaDonusAdresi(state: unknown): string {
  const adres = (state as { katalogAdresi?: unknown } | null)?.katalogAdresi;
  return typeof adres === 'string' && (adres === '/' || adres.startsWith('/?')) ? adres : '/';
}

// '/kitaplar/:id' rotası. Adresteki id geçersizse sunucuya sorulmadan "bulunamadı".
// Asıl içerik KitapDetayi'nda; key={id} sayesinde başka bir kitaba geçilince React onu
// sıfırdan kurar, önceki kitabın rezervasyon mesajı ve düğme durumu ekranda kalmaz.
export function KitapDetaySayfasi() {
  const { id: idMetni } = useParams();
  const id = Number(idMetni);
  const konumDurumu = useLocation().state;
  const katalogAdresi = katalogaDonusAdresi(konumDurumu);
  // Profilim'den dönünce gelen bilgi ("Bilgilerin kaydedildi."); düz metin olarak gösterilir.
  const bilgi = (konumDurumu as { bilgi?: unknown } | null)?.bilgi;
  const ilkMesaj: Mesaj | null = typeof bilgi === 'string' ? { tur: 'basari', metin: bilgi } : null;

  if (!Number.isInteger(id) || id <= 0) {
    return (
      <section className="bolum">
        <HataMesaji mesaj="Kitap bulunamadı." />
        <Link to={katalogAdresi} className="geri-baglanti">
          ‹ Kataloğa dön
        </Link>
      </section>
    );
  }
  return <KitapDetayi key={id} id={id} katalogAdresi={katalogAdresi} ilkMesaj={ilkMesaj} />;
}

interface KitapDetayiProps {
  id: number;
  katalogAdresi: string;
  ilkMesaj: Mesaj | null; // sayfa açılırken gösterilecek mesaj (Profilim'den dönüş)
}

function KitapDetayi({ id, katalogAdresi, ilkMesaj }: KitapDetayiProps) {
  const { kullanici, token, oturumSuresiDoldu } = useOturum();
  const { profilDurumu } = useProfil();
  const [yenile, setYenile] = useState(0); // artınca kitap yeniden çekilir
  const [mesaj, setMesaj] = useState<Mesaj | null>(ilkMesaj); // ilk değer yalnız kurulurken kullanılır
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [rezerveEdildi, setRezerveEdildi] = useState(false);

  const [rezervasyonYenile, setRezervasyonYenile] = useState(0); // artınca rezervasyonlar yeniden çekilir

  const durum = useVeri<KitapDetay>((signal) => kitapGetir(id, signal), [id, yenile]);
  // Durum kartı ("Sıradasın", "Sana ayrıldı") için yalnız üyede kendi rezervasyonları çekilir
  // (var olan GET /rezervasyonlar/benim; ziyaretçi ve kütüphaneci için istek yok).
  const uyeMi = kullanici?.rol === 'uye';
  const rezervasyonlar = useVeri<Rezervasyon[]>(
    async (signal) => {
      if (!uyeMi) return [];
      try {
        return await benimRezervasyonlarimiGetir(token, signal);
      } catch (e) {
        if (e instanceof ApiHatasi && e.status === 401) {
          // ders §10.4.4: çıkış. Sayfa korumalı değil, kullanıcı ziyaretçi olarak kalır; sessiz
          // kalmasın diye rezervasyondaki 401 ile aynı mesaj gösterilir.
          oturumSuresiDoldu();
          setMesaj({ tur: 'hata', metin: 'Oturumunun süresi doldu, tekrar giriş yap.' });
        }
        throw e;
      }
    },
    [token, uyeMi, rezervasyonYenile],
  );
  // Rafta kartı için üyenin aktif ödünç sayısı (en çok 3, Z5): sınırdaysa "ödünç alabilirsin" denmez.
  // Okunamazsa boş sayılır (401 mesajını yukarıdaki istek gösterir; sunucunun 409'u yedek).
  const oduncler = useVeri<Odunc[]>(
    async (signal) => {
      if (!uyeMi) return [];
      try {
        return await benimOdunclerimiGetir(token, signal);
      } catch (e) {
        if (e instanceof DOMException && e.name === 'AbortError') throw e;
        return [];
      }
    },
    [token, uyeMi],
  );
  const aktifOduncSayisi =
    oduncler.tur === 'basarili' ? oduncler.veri.filter((o) => o.durum === 'aktif').length : 0;

  async function rezerveEt() {
    if (gonderiliyor) return; // çift gönderime karşı
    setGonderiliyor(true);
    setMesaj(null);
    try {
      await rezervasyonYap({ kitapId: id }, token);
      setMesaj({ tur: 'basari', metin: "Rezervasyon yapıldı (bekliyor). Hesabım'dan takip edebilirsin." });
      setRezerveEdildi(true);
      setRezervasyonYenile((n) => n + 1); // durum kartı "Sıradasın" olur
    } catch (e) {
      if (e instanceof ApiHatasi && e.status === 401) {
        // Token süresi dolmuş (ders §10.4.4): çıkış; sayfa korumalı değil, ziyaretçi olarak kalır.
        oturumSuresiDoldu();
        setMesaj({ tur: 'hata', metin: 'Oturumunun süresi doldu, tekrar giriş yap.' });
      } else if (e instanceof ApiHatasi && e.status === 409) {
        // "Zaten sıradasın" ya da "rafta nüsha var" (kitap o arada iade edilmiş olabilir):
        // sunucunun mesajı gösterilir ve kitap yeniden çekilir; mesaj ayrı state'te kalır.
        setMesaj({ tur: 'hata', metin: typeof e.detail === 'string' ? e.detail : 'Rezervasyon yapılamadı.' });
        setYenile((n) => n + 1);
        setRezervasyonYenile((n) => n + 1);
      } else if (e instanceof ApiHatasi && typeof e.detail === 'string') {
        setMesaj({ tur: 'hata', metin: e.detail });
      } else {
        setMesaj({ tur: 'hata', metin: e instanceof Error ? e.message : 'Beklenmeyen bir hata oluştu.' });
      }
    } finally {
      setGonderiliyor(false);
    }
  }

  // Durum kartı: ilk uyan gösterilir (hazır → bekliyor → yakında → rafta var → rafta yok).
  // Kütüphaneciye öğrenci kartı ve rezervasyon düğmesi gösterilmez (sunucu da 403 verir).
  function durumKarti(kitap: KitapDetay) {
    const toplam = kitap.nushalar.length;
    const rafta = kitap.raftaSayisi;
    // Üyenin bu kitaptaki açık rezervasyonu. Liste yüklenemezse (401 dışı hata) yok sayılır:
    // "Rezerve et" görünür, basınca sunucu gerekirse 409 "Zaten sıradasın" der.
    const benimkiler =
      rezervasyonlar.tur === 'basarili' ? rezervasyonlar.veri.filter((r) => r.kitapId === kitap.id) : [];
    const hazir = benimkiler.find((r) => r.durum === 'hazir');
    const bekliyor = benimkiler.some((r) => r.durum === 'bekliyor');
    // Rafta duran ama sıradaki birine ayrılmış nüsha var mı (rafta sayısına girmez)
    const ayrilmisVar = kitap.nushalar.some((n) => n.ayrildi);

    // Üyede rezervasyonlar ya da profil okunurken bekler: yanlış düğme bir an görünüp kaybolmasın.
    if (uyeMi && (rezervasyonlar.tur === 'yukleniyor' || profilDurumu.tur === 'yukleniyor')) return <Yukleniyor />;
    // Profili eksik üye yalnız gezer: ödünç/rezervasyon yerine Profilim'e yönlendirilir (sunucu da 409 verir).
    // Okunamazsa (hata) eksik sayılmaz; sunucunun 409'u yedek.
    const profilEksik = uyeMi && profilEksikMi(profilDurumu);

    if (uyeMi && hazir) {
      return (
        <DurumKarti
          renk="yesil"
          baslik="Sana ayrıldı"
          aciklama={`Kitap seni bekliyor${hazir.barkod ? ` (nüsha ${hazir.barkod})` : ''}. Öğrenci kartınla kütüphaneden al.`}
        >
          <Link to="/hesabim" className="dolu-dugme">
            Öğrenci kartını aç
          </Link>
        </DurumKarti>
      );
    }
    if (uyeMi && bekliyor) {
      return (
        <DurumKarti
          renk="lacivert"
          baslik="Sıradasın"
          aciklama="Kitap geri gelip sıra sana ulaşınca Hesabım'da “Hazır” yazar."
        >
          <Link to="/hesabim" className="cerceveli-baglanti">
            Hesabım'a git
          </Link>
        </DurumKarti>
      );
    }
    if (kitap.beklenenTarih !== null) {
      // Henüz gelmemiş kitap: herkese aynı kart, düğme yok (sunucu rezervasyona 409 verir).
      // Tarih geçtiyse eski tarih gösterilmez (ISO gün metinleri sözlük sırasıyla karşılaştırılır).
      const gecikti = kitap.beklenenTarih < bugunMetni();
      return (
        <DurumKarti
          renk="mor"
          baslik="Yakında geliyor"
          aciklama={gecikti ? 'Gecikti, yeni tarih belli değil.' : `Beklenen tarih ${tarihGoster(kitap.beklenenTarih)}.`}
        />
      );
    }
    if (profilEksik) {
      // Başlık rafta durumunu yine söyler. Profilim kaydedince ya da "Şimdilik geç" deyince bu kitaba döner.
      return (
        <DurumKarti
          renk={rafta > 0 ? 'yesil' : 'kahve'}
          baslik={rafta > 0 ? 'Şu an rafta' : 'Şu an rafta yok'}
          aciklama="Kitap almak ya da rezerve etmek için önce bilgilerini tamamla."
        >
          <Link to="/profil" state={{ geldigiYer: `/kitaplar/${id}` }} className="dolu-dugme">
            Bilgilerimi tamamla
          </Link>
        </DurumKarti>
      );
    }
    if (rafta > 0) {
      // Sayılar sunucudan: toplam nüsha ve rafta olanlar. Ödünç alma cümlesi ve öğrenci kartı
      // yalnız üyeye (kütüphaneci ödünç almaz; ziyaretçinin kartı yok). Sınırdaki üyeye
      // önce birini geri vermesi söylenir (Z5).
      const sayilar = `${toplam} nüshanın ${rafta} tanesi rafta.`;
      let aciklama = sayilar;
      if (uyeMi) {
        aciklama =
          aktifOduncSayisi >= ODUNC_LIMITI
            ? `${sayilar} Elinde ${ODUNC_LIMITI} kitap var, yenisini almak için önce birini geri ver.`
            : `${sayilar} Kütüphaneye gidip ödünç alabilirsin.`;
      } else if (kullanici === null) {
        aciklama = `${sayilar} Ödünç almak için öğrenci hesabınla kütüphaneye gel.`;
      }
      return (
        <DurumKarti renk="yesil" baslik="Şu an rafta" aciklama={aciklama}>
          {uyeMi && (
            <Link to="/hesabim" className="cerceveli-baglanti">
              Öğrenci kartını aç
            </Link>
          )}
        </DurumKarti>
      );
    }
    // Rafta yok. Hiç nüshası olmayan (ya da hepsi kayıp) kitap da burada ve rezerve edilebilir:
    // ödev Z6 yalnız "rafta nüshası kalmamış" der, sunucu tek bu kontrolü yapar.
    if (kullanici === null) {
      return (
        <DurumKarti renk="kahve" baslik="Şu an rafta yok" aciklama="Sıraya girmek için önce giriş yapmalısın.">
          {/* Girişten sonra bu kitaba dönülür (geldigiYer) */}
          <Link to="/giris" state={{ geldigiYer: `/kitaplar/${id}` }} className="dolu-dugme">
            Giriş yap
          </Link>
        </DurumKarti>
      );
    }
    if (!uyeMi) {
      return (
        <DurumKarti
          renk="kahve"
          baslik="Şu an rafta yok"
          aciklama={ayrilmisVar ? 'Raftaki nüsha sıradaki öğrenciye ayrıldı.' : 'Bu kitabın rafta nüshası yok.'}
        />
      );
    }
    return (
      <DurumKarti
        renk="kahve"
        baslik="Şu an rafta yok"
        aciklama={
          ayrilmisVar
            ? 'Raftaki nüsha sıradaki birine ayrıldı. Rezerve edersen sıraya girersin.'
            : 'Rezerve edersen sıraya girersin.'
        }
      >
        <button type="button" className="dolu-dugme" onClick={rezerveEt} disabled={gonderiliyor || rezerveEdildi}>
          {gonderiliyor ? 'Gönderiliyor…' : 'Rezerve et'}
        </button>
      </DurumKarti>
    );
  }

  return (
    <section className="bolum odunc-detay">
      <Link to={katalogAdresi} className="geri-baglanti">
        ‹ Kataloğa dön
      </Link>

      {mesaj && (
        <p
          className={mesaj.tur === 'basari' ? 'bilgi' : 'sayfa-hata'}
          role={mesaj.tur === 'basari' ? 'status' : 'alert'}
        >
          {mesaj.metin}
        </p>
      )}

      {durum.tur === 'yukleniyor' && <Yukleniyor />}
      {durum.tur === 'hata' && <HataMesaji mesaj={durum.mesaj} />}
      {durum.tur === 'basarili' && (
        <div className="odunc-detay-izgara">
          <div className="odunc-detay-kapak">
            <KitapKapagi kitap={durum.veri} />
          </div>

          <div className="odunc-detay-icerik">
            <h2>{durum.veri.baslik}</h2>
            <p className="kitap-yazar">{durum.veri.yazar}</p>
            <ul className="kitap-etiketleri">
              {durum.veri.beklenenTarih !== null && (
                <li className="rozet rozet-yakinda">Yakında</li>
              )}
              <li>{durum.veri.kategori}</li>
              <li>{durum.veri.yayinYili}</li>
              <li>ISBN {durum.veri.isbn}</li>
            </ul>

            {/* Özetin ilk iki satırı (CSS line-clamp, sonu …) ve "Kitap hakkında" ekranına bağlantı.
                Özeti olmayan kitapta ikisi de yok. Metin düz yazı olarak basılır (HTML değil). */}
            {durum.veri.ozet?.trim() && (
              <div className="kitap-ozet-ozeti">
                <p className="kitap-ozet-kisa">{durum.veri.ozet}</p>
                <Link
                  to={`/kitaplar/${id}/hakkinda`}
                  state={{ katalogAdresi }}
                  className="cerceveli-baglanti daha-fazla"
                >
                  Daha fazlası ›
                </Link>
              </div>
            )}

            {durumKarti(durum.veri)}

            {/* Kütüphaneciye bugünkü gibi yönetim kutusu (düğmeli nüsha tablosu içinde);
                diğerlerine rezervasyon anlatımı + nüsha listesi */}
            {kullanici?.rol === 'kutuphaneci' ? (
              <KitapYonetimi
                kitap={durum.veri}
                katalogAdresi={katalogAdresi}
                onMesaj={setMesaj}
                onDegisti={() => setYenile((n) => n + 1)}
              />
            ) : (
              <div className="odunc-islem-kartlari">
                {/* Yakında kitap rezerve edilemez: anlatım yalnız gelmiş kitapta */}
                {durum.veri.beklenenTarih === null && (
                  <section className="odunc-islem-karti">
                    <h3>Rezervasyon nasıl işler?</h3>
                    <ol className="adim-listesi">
                      <li>Rafta nüsha yoksa rezerve et, sıraya gir.</li>
                      <li>Bir nüsha geri gelince sıradaki ilk kişiye ayrılır, başkasına verilmez.</li>
                      <li>Hesabım'da “Hazır” görünce kütüphaneden al. Vazgeçersen iptal et, sıradakine geçer.</li>
                    </ol>
                  </section>
                )}

                <section className="odunc-islem-karti">
                  <div className="kart-baslik-satiri">
                    <h3>Nüshalar</h3>
                    <span className="satir-alt">
                      Rafta {durum.veri.raftaSayisi} / {durum.veri.nushalar.length}
                    </span>
                  </div>
                  {durum.veri.nushalar.length === 0 ? (
                    <p>Bu kitabın henüz nüshası yok.</p>
                  ) : (
                    <ul className="nusha-listesi">
                      {durum.veri.nushalar.map((nusha) => (
                        <li key={nusha.id}>
                          <span className="nusha-barkod">{nusha.barkod}</span>
                          {/* Rafta ama sıradaki birine ayrılmış nüsha "Ayrıldı" görünür (kime olduğu yok) */}
                          {nusha.ayrildi ? (
                            <span className="rozet rozet-ayrildi">Ayrıldı</span>
                          ) : (
                            <span className={`rozet rozet-${nusha.durum}`}>{DURUM_ETIKETI[nusha.durum]}</span>
                          )}
                        </li>
                      ))}
                    </ul>
                  )}
                </section>
              </div>
            )}
          </div>
        </div>
      )}
    </section>
  );
}

interface DurumKartiProps {
  renk: 'yesil' | 'lacivert' | 'kahve' | 'mor';
  baslik: string;
  aciklama: string;
  children?: ReactNode; // sağdaki düğme (yoksa boş)
}

// Beyaz kart, solda 6px renkli kenar; durum yazısı + açıklama, sağda düğme.
// Durum yalnız renkle değil, yazıyla da söylenir.
function DurumKarti({ renk, baslik, aciklama, children }: DurumKartiProps) {
  return (
    <div className={`durum-karti durum-${renk}`}>
      <div className="durum-karti-metin">
        <p className="durum-karti-baslik">{baslik}</p>
        <p className="satir-alt">{aciklama}</p>
      </div>
      {children}
    </div>
  );
}
