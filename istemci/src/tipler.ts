// Sunucunun döndürdüğü kayıtların tipleri. Alan adları arka uçtaki Pydantic
// çıktı modellerinin (sunucu/app/modeller.py) camelCase JSON karşılıklarıdır.
// Girdi tipleri (ör. KitapOlusturGirdisi) ilgili api/*.ts dosyasında tanımlanır.

export type Rol = 'uye' | 'kutuphaneci';

export interface Kullanici {
  id: number; // Üye numarası (Hesabım'da gösterilir, ödünç formuna yazılır)
  kullaniciAdi: string;
  rol: Rol;
  olusturmaZamani: string; // ISO 8601 zaman damgası
}

export interface Kitap {
  id: number;
  baslik: string;
  yazar: string;
  isbn: string;
  yayinYili: number;
  kategori: string;
  ozet: string | null; // isteğe bağlı tanıtım; paragraflar boş satırla ayrılır
  // Henüz gelmemiş kitabın beklenen günü ("2027-01-05"). Doluysa kitap "yakında":
  // sunucu bu alanı ilk nüsha eklenince boşaltır, nüshası olan kitaba vermez.
  beklenenTarih: string | null;
}

// GET /kitaplar listesindeki kitap: yalnız okunur nüsha sayıları da gelir
// (kütüphaneci panelindeki "Rafta 2 / 3"; katalog kartı kullanmaz).
export interface KitapListeOgesi extends Kitap {
  nushaSayisi: number;
  raftaSayisi: number;
}

export type NushaDurumu = 'rafta' | 'oduncte' | 'kayip';

export interface Nusha {
  id: number;
  kitapId: number;
  barkod: string;
  durum: NushaDurumu;
  ayrildi: boolean; // yalnız okunur: rafta ama sıradaki birine ayrıldı (kime olduğu yok)
}

// Nüsha ekle / güncelle cevabı (yalnız kütüphaneci): bir nüsha birine ayrıldıysa o öğrencinin
// numarası ve ayrılan nüshanın barkodu, yoksa null. Kayıpta ayrılan nüsha kitabın BAŞKA bir nüshasıdır.
export interface NushaIslemSonucu extends Nusha {
  ayrilanOgrenciNo: string | null;
  ayrilanBarkod: string | null;
}

// GET /kitaplar/{id}: kitap + nüshaları + rafta sayısı
export interface KitapDetay extends Kitap {
  nushalar: Nusha[];
  raftaSayisi: number;
}

export type OduncDurumu = 'aktif' | 'iade_edildi';

export interface Odunc {
  id: number;
  nushaId: number;
  kullaniciId: number;
  alisTarihi: string; // ISO 8601
  sonIadeTarihi: string; // ISO 8601; geçmişse ve durum 'aktif'se gecikmiş
  iadeTarihi: string | null; // iade edilmemişse null
  durum: OduncDurumu;
  uzatildi: boolean; // E5: süre bir kez uzatıldıysa true
  // Yalnız okunur ekran alanları (sunucu ilişkilerden doldurur)
  barkod: string;
  kitapId: number; // kapak ve detay bağlantısı için
  kitapBaslik: string;
  kullaniciAdi: string;
}

// POST /oduncler/{id}/iade cevabı: kitabı bekleyen varsa nüsha ona ayrılır, numarası döner.
export interface IadeSonucu extends Odunc {
  ayrilanOgrenciNo: string | null;
}

export type RezervasyonDurumu = 'bekliyor' | 'hazir' | 'iptal' | 'tamamlandi';

export interface Rezervasyon {
  id: number;
  kitapId: number;
  kullaniciId: number;
  olusturmaZamani: string; // ISO 8601
  durum: RezervasyonDurumu;
  kitapBaslik: string; // yalnız okunur ekran alanı
  kullaniciAdi: string; // yalnız okunur: öğrenci numarası (panelin "Takip" sekmesi)
  barkod: string | null; // yalnız okunur: hazırsa ayrılan nüshanın barkodu, değilse null
}

// Oturumdaki kullanıcı: id ve rol token'dan (sub, rol), kullaniciAdi giriş formundan.
// GET/PUT /profil: yalnız giriş yapan üyenin kendi bilgileri. Boş alan null.
// tamam: hepsi dolu mu (değilse kütüphaneci ödünç veremez, sunucu 409).
export interface Profil {
  adSoyad: string | null;
  ogrenciNo: string | null;
  fakulte: string | null;
  bolum: string | null;
  sinif: string | null;
  ePosta: string | null;
  tamam: boolean;
  ayinOkuru: string | null; // yalnız okunur: geçen ayın ilk 3'ündeyse "Kasım 2026" (kart rozeti)
}

// GET /okur-ligi (yalnız öğrenci). Satırlarda yalnız görünen ad ("Elif K.") ve sayı var.
export interface OkurLigiSatiri {
  sira: number;
  ad: string;
  kitapSayisi: number;
  benim: boolean;
}

export interface OkurLigi {
  ay: string; // "Aralık"
  yil: number;
  kalanGun: number; // ayın son gününe kaç gün var (son gün 0)
  katiliyorum: boolean;
  gorunenAdim: string | null; // "Elif K." (profil eksikse null)
  siralama: OkurLigiSatiri[]; // en çok 10
  benimSatirim: OkurLigiSatiri | null; // ilk 10'un dışındaysam
  ilk3IcinGereken: number | null; // ilk 3'teysem ya da katılmıyorsam null
  gecenAy: { ay: string; yil: number; ilkUc: OkurLigiSatiri[] };
}

// GET /secenekler (girişsiz): Profilim'deki seçim kutularının listeleri. Liste sunucuda
// tek yerde (app/akademik.py); ön yüz kopyasını tutmaz.
export interface Fakulte {
  ad: string;
  bolumler: string[];
}

export interface ProfilSecenekleri {
  fakulteler: Fakulte[];
  siniflar: string[];
}

export interface OturumKullanicisi {
  id: number; // üye numarası
  kullaniciAdi: string;
  rol: Rol;
}

// GET /okuma (yalnız öğrenci): Hesabım'daki "Okuma hedefi" ve "Rozetlerin" kartları.
// Hiçbiri saklanmaz, ödünçlerden hesaplanır; yalnız aylık hedef saklanır.
export interface Rozet {
  kod: string; // "ilk_kitap" | "zamaninda" | "tur_gezgini" | "kitap_kurdu"
  ad: string; // "Tür gezgini"
  kazanildi: boolean;
  sayi: number; // şu anki sayı
  gereken: number; // kazanmak için gereken
}

export interface OkumaOzeti {
  ay: string; // "Aralık"
  yil: number;
  kalanGun: number; // ayın son gününe kaç gün var (son gün 0)
  aylikHedef: number | null; // 1-20; yoksa null
  buAyOkunan: number; // Okur Ligi'nin sayım kuralıyla
  buYilOkunan: number; // aynı kural, bu takvim yılı (yil): yılda alınan farklı kitap
  rozetler: Rozet[];
}

// E1 canlı bildirim (WebSocket /ws/bildirimler): sunucudan gelen mesajlar, `tip` alanıyla ayrılır.
// "baglandi": kimlik kabul edildi; "rezervasyon_hazir": rezervasyonun hazır, nüsha sana ayrıldı.
export type BildirimMesaji =
  | { tip: 'baglandi' }
  | { tip: 'rezervasyon_hazir'; rezervasyonId: number; kitapBaslik: string };
