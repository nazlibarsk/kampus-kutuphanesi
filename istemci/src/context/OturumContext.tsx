import { createContext, useEffect, useState, type ReactNode } from 'react';
import type { OturumKullanicisi, Rol } from '../tipler.ts';
import { girisYap as girisYapApi, kayitOl as kayitOlApi } from '../api/auth.ts';

// Token React state'te tutulur, sayfa yenilemede kaybolmasın diye localStorage'a
// yedeklenir (ders Hf.10 §10.4.1; XSS riski raporda belirtilir).
export interface OturumBaglami {
  kullanici: OturumKullanicisi | null;
  token: string | null;
  yukleniyor: boolean;
  // beklenenRol verilirse ve hesabın rolü farklıysa oturum açılmaz (GirisTuruHatasi).
  girisYap: (kullaniciAdi: string, sifre: string, beklenenRol?: Rol) => Promise<void>;
  kayitOl: (kullaniciAdi: string, sifre: string) => Promise<void>;
  cikisYap: () => void;
  // Sunucu 401 dediğinde (token süresi doldu): çıkış + giriş sayfasında bilgi mesajı.
  oturumSuresiDoldu: () => void;
  sureDoldu: boolean;
}

export const OturumContext = createContext<OturumBaglami | null>(null);

// Kayıt oluştu ama ardından otomatik giriş başarısız oldu: KayitSayfasi bunu
// "kayıt olmadı" sanılmasın diye ayrı ele alır.
export class KayitSonrasiGirisHatasi extends Error {}

// Şifre doğru ama hesap seçilen giriş türüne uymuyor (öğrenci formundan personel
// hesabı ya da tersi). Mesajı giriş sayfası olduğu gibi gösterir.
export class GirisTuruHatasi extends Error {}

const TOKEN_ANAHTARI = 'oturum-token';
const KULLANICI_ADI_ANAHTARI = 'oturum-kullanici-adi';

interface TokenBilgisi {
  id: number;
  rol: Rol;
  exp: number; // saniye cinsinden son geçerlilik zamanı
}

// JWT'nin orta parçasını (payload) base64url çözer. Bu bir DOĞRULAMA değildir:
// imzayı yalnız sunucu denetler. Biçim bozuksa ya da beklenen alanlar yoksa
// çökmek yerine null döner (localStorage elle bozulmuş olabilir).
function tokenCoz(token: string): TokenBilgisi | null {
  try {
    const [, payloadBolumu] = token.split('.');
    const veri = JSON.parse(atob(payloadBolumu.replace(/-/g, '+').replace(/_/g, '/')));
    const id = Number(veri.sub);
    if (!Number.isInteger(id) || id <= 0) return null;
    if (veri.rol !== 'uye' && veri.rol !== 'kutuphaneci') return null;
    if (typeof veri.exp !== 'number') return null;
    return { id, rol: veri.rol, exp: veri.exp };
  } catch {
    return null;
  }
}

function suresiDolmus(exp: number): boolean {
  return exp * 1000 <= Date.now(); // exp saniye, Date.now() milisaniye
}

interface OturumProviderProps {
  children: ReactNode;
}

export function OturumProvider({ children }: OturumProviderProps) {
  const [kullanici, setKullanici] = useState<OturumKullanicisi | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [yukleniyor, setYukleniyor] = useState(true);
  const [sureDoldu, setSureDoldu] = useState(false);

  // İlk açılışta yedekten geri yükle. Kayıt eksik, bozuk ya da süresi
  // dolmuşsa yedek silinir ve kullanıcı çıkış yapmış sayılır.
  useEffect(() => {
    const kayitliToken = localStorage.getItem(TOKEN_ANAHTARI);
    const kayitliAd = localStorage.getItem(KULLANICI_ADI_ANAHTARI);
    const bilgi = kayitliToken ? tokenCoz(kayitliToken) : null;
    if (kayitliToken && kayitliAd && bilgi && !suresiDolmus(bilgi.exp)) {
      setToken(kayitliToken);
      setKullanici({ id: bilgi.id, kullaniciAdi: kayitliAd, rol: bilgi.rol });
    } else {
      localStorage.removeItem(TOKEN_ANAHTARI);
      localStorage.removeItem(KULLANICI_ADI_ANAHTARI);
      // Token bozuk değil ama süresi geçmişse giriş sayfası bunu söylesin.
      if (bilgi && suresiDolmus(bilgi.exp)) setSureDoldu(true);
    }
    setYukleniyor(false);
  }, []);

  async function girisYap(kullaniciAdi: string, sifre: string, beklenenRol?: Rol) {
    const cevap = await girisYapApi(kullaniciAdi, sifre); // 401'de ApiHatasi fırlatır
    const bilgi = tokenCoz(cevap.accessToken);
    if (!bilgi) {
      throw new Error('Sunucudan beklenmeyen bir cevap geldi.');
    }
    // Giriş türü kontrolü YALNIZ ARAYÜZ KOLAYLIĞIDIR, güvenlik değildir: asıl yetki
    // sunucuda (get_current_kutuphaneci / get_current_uye → 403). Rol uymazsa token
    // state'e ve localStorage'a hiç yazılmaz, oturum açılmaz.
    if (beklenenRol && bilgi.rol !== beklenenRol) {
      throw new GirisTuruHatasi(
        bilgi.rol === 'kutuphaneci'
          ? "Bu bir personel hesabı. Lütfen Personel Girişi'ni kullanın."
          : "Bu bir öğrenci hesabı. Lütfen Öğrenci Girişi'ni kullanın.",
      );
    }
    setToken(cevap.accessToken);
    setKullanici({ id: bilgi.id, kullaniciAdi, rol: bilgi.rol });
    localStorage.setItem(TOKEN_ANAHTARI, cevap.accessToken);
    localStorage.setItem(KULLANICI_ADI_ANAHTARI, kullaniciAdi);
    setSureDoldu(false);
  }

  // Kayıttan sonra otomatik giriş (ders kodundaki gibi).
  async function kayitOl(kullaniciAdi: string, sifre: string) {
    await kayitOlApi({ kullaniciAdi, sifre }); // 409/422'de ApiHatasi fırlatır
    try {
      await girisYap(kullaniciAdi, sifre);
    } catch {
      throw new KayitSonrasiGirisHatasi();
    }
  }

  function oturumuTemizle() {
    setToken(null);
    setKullanici(null);
    localStorage.removeItem(TOKEN_ANAHTARI);
    localStorage.removeItem(KULLANICI_ADI_ANAHTARI);
  }

  // "Çıkış Yap" düğmesi: süre mesajı gösterilmez.
  function cikisYap() {
    oturumuTemizle();
    setSureDoldu(false);
  }

  function oturumSuresiDoldu() {
    oturumuTemizle();
    setSureDoldu(true);
  }

  const deger: OturumBaglami = {
    kullanici,
    token,
    yukleniyor,
    girisYap,
    kayitOl,
    cikisYap,
    oturumSuresiDoldu,
    sureDoldu,
  };

  return <OturumContext.Provider value={deger}>{children}</OturumContext.Provider>;
}
