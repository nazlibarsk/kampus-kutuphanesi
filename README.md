# KiTapÜs – Kampüs Kütüphanesi (Proje 1)

IST4017 Web Programlama, Proje 1. KiTapÜs, kampüs kütüphanesi için ödünç ve rezervasyon uygulamasıdır.
Ad "kitap" ve "kampüs" sözcüklerinden gelir ve KTÜ harflerini içerir: büyük yazılan K, T ve Ü.
Arka uç FastAPI + SQLite, ön yüz React + TypeScript.

## Hızlı deneme

Kurulumu yaptıktan ve tohum verisini yükledikten sonra (aşağıdaki adımlar) bu hesaplarla giriş yapabilirsiniz.
Bütün adlar, numaralar ve e-postalar uydurmadır.

| Rol | Giriş ekranı | Kullanıcı | Şifre | Ad |
|---|---|---|---|---|
| Kütüphaneci | Personel Girişi | `kutuphaneci@example.com` | `kutuphaneci123` | Ayşe Demir |
| Öğrenci (üye) | Öğrenci Girişi | `260001` | `uye123` | Elif Kaya (üye no 2, aylık okuma hedefi 5) |
| Öğrenci (üye) | Öğrenci Girişi | `260002` | `uye123` | Mert Aydın (üye no 3) |
| Öğrenci (Okur Ligi örnekleri) | Öğrenci Girişi | `260004` … `260009` | `uye123` | |

- **Yeni üye 6 rakamlı numarayla kaydolur ve kitap almadan önce Profilim'i doldurur.** Öğrenci numarası tam 6 rakamdır
  ve 0 ile başlamaz (ör. `260003`). Kayıttan hemen sonra Profilim açılır. Ad soyad, fakülte, bölüm, sınıf ve e-posta
  doldurulmadan öğrenci rezervasyon yapamaz, kütüphaneci de ona ödünç veremez (409). Tohumdaki öğrencilerin profili dolu.
- **Aylak Adam'ın tek nüshası (B006-1) 260002'ye ayrıldı.** 260001 bu kitabı geri verdi, sırada bekleyen 260002'ydi.
  Nüsha rafta duruyor ama yalnız 260002'ye verilir. Kütüphaneci başkasına vermek isterse 409 "Bu nüsha sırada bekleyen
  260002 için ayrıldı" alır. 260002 Hesabım'da "Hazır, kütüphaneden al · Kitap barkodu B006-1" görür.
- Tohumdaki diğer örnekler:
  - 260001'de Kürk Mantolu Madonna (aktif) ve Zamanın Kısa Tarihi (gecikmiş) var. Tutunamayanlar'ı sırada bekliyor.
  - 260002'de Tutunamayanlar (aktif) ve Sapiens (gecikmiş) var.
  - Huzur'un bir nüshası kayıp.
  - Sapiens'e rezervasyon yok: ödevin kontrol noktası (§1.7) bu kitapla denenebilir.
  - Beyaz Kale ve Bir Bilim Adamının Romanı "Yakında" kitaplar; Cesur Yeni Dünya'nın beklenen tarihi geçmiş.
- Kütüphaneci giriş yapınca panele (`/kutuphaneci`) gider. Öğrenciler kataloğu, Hesabım'ı ve Okur Ligi'ni görür.
  Giriş yapmadan da katalog ve kitap sayfaları açılır.

## Proje nedir?

Öğrenciler kataloğu gezer, rafta nüshası kalmayan kitaba rezervasyon yapar ve kendi ödünçlerini izler. Kütüphaneci kitap
ve nüsha ekler, kitabı barkodla ödünç verir ve iade alır, gecikmiş ödünçleri görür.

**Roller**

- **Ziyaretçi:** katalog ve kitap sayfası.
- **Üye (öğrenci):** rezervasyon yapar ve iptal eder. Hesabım'da ödünçlerini ve rezervasyonlarını görür. Süre uzatır (E5).
  Profilim'i doldurur, okuma hedefi koyar ve Okur Ligi'ne katılır.
- **Kütüphaneci:** panelden ödünç verir ve iade alır. Gecikmiş ve diğer ödünçleri ayrı başlıklarda görür.
  Kitap ve nüsha yönetir (nüshayı kayıp yapar, barkodunu düzeltir), bir öğrenciye geçici şifre verir.

**Temel kurallar**

- Bir üyenin en çok 3 aktif ödüncü olabilir.
- Ödünç süresi 14 gündür. Bir nüshanın aynı anda tek aktif ödüncü olur.
- İade edilen nüsha rafa döner. Kitabı sırada bekleyen varsa nüsha sıradaki ilk kişiye ayrılır.
- Bir üyenin aynı kitapta tek aktif rezervasyonu olur.

**Ödevin ötesindeki özellikler**

- **Profilim:** öğrenci ad soyad, fakülte, bölüm, sınıf ve e-postasını doldurur; profili eksik öğrenci ödünç alamaz,
  rezervasyon yapamaz.
- **Hazır rezervasyon ve sıra:** iade edilen ya da yeni eklenen nüsha sıradaki ilk öğrenciye ayrılır ve yalnız ona verilir.
- **Canlı bildirim (E1):** nüsha bir öğrenciye ayrılınca o öğrencinin açık sekmelerine "Tutunamayanlar senin için
  ayrıldı" bildirimi düşer, açıksa Hesabım'daki liste kendiliğinden yenilenir.
- **Kitap hakkında:** her kitabın özeti ayrı bir sayfada okunur, altında aynı türden başka kitaplar önerilir.
- **Yakında gelecekler:** kütüphaneci henüz gelmemiş kitabı beklenen tarihiyle ekler; katalogda mor "Yakında" rozetiyle görünür.
- **Takip sekmesi:** kütüphaneci bu hafta geri gelecek kitapları ve rezervasyon sıralarını tek ekranda görür.
- **Okur Ligi:** katılan öğrenciler bu ay okudukları farklı kitap sayısıyla sıralanır; geçen ayın ilk 3'ü kartında
  "Ayın Okuru" rozeti taşır.
- **Bugün ne okusam?:** katalogdaki sarı bağlantı, seçilen türde (ya da "Fark etmez") şu an rafta olan bir kitabı rastgele önerir.
- **Okuma hedefi:** öğrenci Hesabım'da ayda kaç kitap okumak istediğini yazar, ilerleme çubuğunda bu ayki durumunu ve
  kartın altında bu yıl okuduğu kitap sayısını görür.
- **Rozetler:** ödünçlerden hesaplanan dört rozet (İlk kitap, Zamanında, Tür gezgini, Kitap kurdu) Hesabım'da kazanıldı
  ya da "2 / 3 farklı tür" gibi ilerlemesiyle görünür.

**Teknolojiler**

- Arka uç: Python 3.12, FastAPI, Pydantic 2, SQLAlchemy 2, SQLite, bcrypt, PyJWT, pydantic-settings; FastAPI'yi
  çalıştıran uvicorn ve giriş formunu okuyan python-multipart.
- Testler: pytest + httpx (FastAPI TestClient httpx'e ihtiyaç duyar).
- Ön yüz: React 19, TypeScript, Vite, `react-router` 8, düz CSS.
- İsteğe bağlı dağıtım (E2): Docker, docker compose, nginx.

**Klasörler**

```
sunucu/              FastAPI uygulaması (app/), testler (tests/) ve Dockerfile
istemci/             React uygulaması (src/), Dockerfile ve nginx.conf
docker-compose.yml   E2: ikisini tek komutla çalıştırır
```

## Sıfırdan kurulum (Windows)

Gerekenler:

- **Python 3.12**
- **Node.js 24 LTS** (en az 24.13.0) ve npm
- Git
- Docker Desktop yalnız E2 (docker compose) için gerekir. Aşağıdaki normal kurulumda kullanılmaz.

Komutlar PowerShell içindir. Depoyu klonlayıp proje klasörüne girin:

```powershell
git clone https://github.com/nazlibarsk/kampus-kutuphanesi.git
cd kampus-kutuphanesi
```

Depo özeldir; klonlamak için GitHub'da depoya erişim izniniz olmalı.

### 1. Arka uç

```powershell
cd sunucu
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

- `requirements-dev.txt` hem çalışma paketlerini (`requirements.txt`) hem de test paketlerini (pytest, httpx) kurar.
  Yalnız çalıştırmak için `pip install -r requirements.txt` yeterli.
- PowerShell `Activate.ps1`'i engellerse yalnız bu pencere için şunu çalıştırıp yeniden deneyin:
  `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`.

### 2. `.env` dosyası

```powershell
copy .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

1. İkinci komutun yazdığı değeri `.env` içinde `SECRET_KEY=` satırına yapıştırın.
2. Diğer değerler örnekteki gibi kalabilir.

| Değişken | Zorunlu | Varsayılan | Açıklama |
|---|---|---|---|
| `SECRET_KEY` | evet | yok | JWT imza anahtarı, en az 32 bayt, gizli |
| `ALGORITHM` | hayır | `HS256` | JWT algoritması |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | hayır | `60` | Oturum süresi (dakika) |
| `VERITABANI_YOLU` | hayır | `kutuphane.db` | SQLite dosyası |
| `HIZ_SINIRI_MAX_DENEME` | hayır | `5` | Aynı IP ve kullanıcı adıyla pencere başına en çok giriş denemesi (E3) |
| `HIZ_SINIRI_PENCERE_SANIYE` | hayır | `60` | Hız sınırı penceresi (saniye) |

`.env` ve `*.db` git'e girmez; depoda yalnız `.env.example` bulunur.

### 3. Tohum verisi

`sunucu/` klasöründe, `.venv` etkinken:

```powershell
python -m app.tohum
```

- Tablolar oluşur. Bunlar eklenir:
  - kütüphaneci, iki tanıtım öğrencisi ve altı Okur Ligi öğrencisi
  - 31 kitap ve nüshaları (3'ü "Yakında")
  - ödünç ve rezervasyon örnekleri
- Veritabanında zaten veri varsa betik hiçbir şeyi silmez, tohumlamayı atlar.
- Tohumdaki tarihler **yüklendiği güne göre** hesaplanır (ör. "3 gün önce alındı"). Günler geçtikçe aktif ödünçler de
  gecikmiş görünmeye başlar. Okur Ligi'nin "bu ay" sıralaması da yükleme gününe göre kurulur. Tohum ayın ilk günlerinde
  yüklenirse bu ayın sıralaması kısa kalır.
- **Denemeden ya da sunumdan hemen önce:**
  1. Sunucuyu durdurun.
  2. `kutuphane.db`'yi silin (`del kutuphane.db`).
  3. `python -m app.tohum` ile yeniden yükleyin.
- Model değiştiğinde de aynısı yapılır (projede Alembic yok).

### 4. Ön yüz

```powershell
cd ..\istemci
npm install
```

## Çalıştırma

İki ayrı PowerShell penceresi açın.

**Sunucu** (`sunucu/` klasöründe, `.venv` etkin):

```powershell
uvicorn app.main:app --reload
```

> **Sunumda `--reload` olmadan çalıştırın:** `uvicorn app.main:app`. Windows'ta otomatik yenileme bazen
> "Reloading..." satırından sonra takılıyor ve sunucu eski kodla çalışmaya devam ediyor.

- API `http://127.0.0.1:8000` adresinde çalışır.
- Etkileşimli belgeler `http://127.0.0.1:8000/docs` adresindedir.

**İstemci** (`istemci/` klasöründe):

```powershell
npm run dev
```

- Tarayıcıda `http://localhost:5173` açın.
- Ön yüz API'ye `http://127.0.0.1:8000` adresinden bağlanır (`istemci/src/api/istemci.ts` → `TABAN_URL`).
- Sunucu CORS'ta yalnız `http://localhost:5173`'e izin verir. Sayfayı `127.0.0.1:5173` ile açarsanız istekler
  engellenir.

## Testler ve denetim komutları

**Arka uç** (`sunucu/` klasöründe, `.venv` etkin):

```powershell
python -m pytest -q
```

- 251 test var (15 dosyada; yetki testleri her kaynağın kendi dosyasında).
- Testler bellekte ayrı bir veritabanı kullanır (`VERITABANI_YOLU=":memory:"`), `kutuphane.db`'ye dokunmaz.
- Testler ayrıca kendi test `SECRET_KEY`'ini kurar.

**Ön yüz** (`istemci/` klasöründe):

```powershell
npx tsc --noEmit -p tsconfig.app.json
npx tsc --noEmit -p tsconfig.node.json
npx tsc -b
npm run build
```

> **Dikkat:** `istemci/` kökünde yalnız `npx tsc --noEmit` yazmak **hiçbir dosyayı denetlemez**. Kök `tsconfig.json`
> yalnız iki alt yapılandırmaya referans verir (`"files": []`). Bu yüzden komutun hatasız bitmesi bir şey kanıtlamaz.
> Doğru komutlar şunlardır:
> - `-p tsconfig.app.json`: uygulama kodu.
> - `-p tsconfig.node.json`: Vite yapılandırması.
> - `npx tsc -b`: ikisini birden yapar.

## Uç nokta özeti

- Erişim sütunundaki "giriş" giriş yapmış herkes demektir.
- Token yoksa 401, rol uymazsa 403 döner.
- Ayrıntılı şemalar `/docs` adresindedir.

| Yöntem ve yol | Erişim | Ne yapar |
|---|---|---|
| `POST /auth/kayit` | herkes | Öğrenci kaydı (6 rakamlı numara); 201, aynı numara 409 |
| `POST /auth/token` | herkes | Giriş (form: `username`, `password`), JWT döner |
| `POST /auth/gecici-sifre` | kütüphaneci | Öğrenciye geçici şifre koyar (şifreyi ön yüz üretir); 204 |
| `GET /kitaplar` | herkes | Katalog: `?kategori=`, `?q=` (E4), `?sayfa=`, `?boyut=` |
| `GET /kitaplar/{id}` | herkes | Kitap ve nüshaları, rafta sayısı |
| `GET /kitaplar/yakinda` | kütüphaneci | Henüz gelmemiş ("Yakında") kitaplar |
| `GET /kitaplar/oneri` | herkes | "Bugün ne okusam?": rafta bir kitap, rastgele (`?kategori=`, `?haric=`); yoksa 404 |
| `POST /kitaplar` · `PUT /kitaplar/{id}` · `DELETE /kitaplar/{id}` | kütüphaneci | Kitap ekle / güncelle / sil |
| `POST /kitaplar/{id}/nushalar` | kütüphaneci | Nüsha ekle |
| `GET /nushalar?barkod=` | kütüphaneci | Barkodla nüsha bul (ödünç ve iade formları) |
| `PATCH /nushalar/{id}` · `DELETE /nushalar/{id}` | kütüphaneci | Nüshayı kayıp yap / rafa koy, barkodunu düzelt; geçmişi olmayan nüshayı sil |
| `POST /oduncler` | kütüphaneci | Ödünç ver (`nushaId`, `kullaniciId`) |
| `GET /oduncler` | kütüphaneci | Tüm ödünçler; `?gecikmis=true` yalnız gecikmişler |
| `GET /oduncler/benim` | giriş | Kendi ödünçlerim |
| `POST /oduncler/{id}/iade` | kütüphaneci | İade al |
| `POST /oduncler/{id}/uzat` | ödüncün sahibi | Süreyi 7 gün uzat (E5) |
| `POST /rezervasyonlar` | üye | Rezervasyon yap |
| `GET /rezervasyonlar/benim` | giriş | Kendi rezervasyonlarım |
| `GET /rezervasyonlar` | kütüphaneci | Aktif rezervasyonlar ve sıraları (Takip sekmesi) |
| `DELETE /rezervasyonlar/{id}` | rezervasyonun sahibi | Rezervasyonu iptal et |
| `GET /profil` · `PUT /profil` | giriş | Kendi profilim |
| `PUT /profil/sifre` | giriş | Kendi şifremi değiştir (mevcut şifre yanlışsa 400) |
| `GET /secenekler` | herkes | Profil formundaki fakülte, bölüm ve sınıf listesi |
| `GET /okur-ligi` · `PUT /okur-ligi/katilim` | üye | Aylık okuma sıralaması, katıl / çık |
| `GET /okuma` | üye | Kendi okuma özetim: aylık hedef, bu ay ve bu yıl okunan, dört rozet |
| `PUT /okuma/hedef` | üye | Aylık hedefi koy ya da değiştir (1-20), `null` ile kaldır |
| `WS /ws/bildirimler` | üye | Canlı bildirim (E1, WebSocket). Token ilk mesajla gelir, adrese yazılmaz |

## Ek puanlar nasıl denenir?

### E1: Canlı rezervasyon bildirimi (WebSocket)

Tohum verisinde Tutunamayanlar'ın tek nüshası (`B001-1`) 260002'de, 260001 de onu sırada bekliyor.

1. Bir tarayıcı penceresinde `260001` / `uye123` ile giriş yapın ve Hesabım'ı açın. Tutunamayanlar "Bekliyor" görünür.
2. İkinci bir pencerede (gizli pencere ya da başka tarayıcı) `kutuphaneci@example.com` / `kutuphaneci123` ile girin.
   Kütüphaneci Paneli'nin "Ödünç ve iade" sekmesinde iade formuna `B001-1` yazıp "İade al"a basın.
3. Öğrencinin penceresinde sayfa yenilenmeden sağ altta (telefonda altta) "**Tutunamayanlar** senin için ayrıldı"
   bildirimi çıkar. Hesabım'daki satır kendiliğinden "Hazır" olur. "Hesabım'a git" bağlantısı ve × düğmesi bildirimi
   kapatır. Ekran okuyucu cümleyi bir kez okur.
4. Öğrencinin iki sekmesi açıksa bildirim ikisine de düşer. Başka öğrencilere (ör. 260002) ve kütüphaneciye gitmez.

**Nasıl çalışır?**

- Giriş yapan öğrenci `ws://127.0.0.1:8000/ws/bildirimler` adresine bağlanır. Token adrese yazılmaz; bağlantı açılınca
  ilk mesajla (`{"tip": "kimlik", "token": "..."}`) gönderilir.
- Sunucu önce Origin'e bakar (yalnız `http://localhost:5173`). Token 5 saniyede gelmezse, bozuksa ya da süresi
  dolmuşsa bağlantıyı 4401 koduyla kapatır. Kütüphaneciyi 4403 koduyla kapatır. Token'ın süresi bağlıyken dolarsa da
  bağlantıyı 4401 ile kapatır; ön yüz bu durumda çıkış yapar.
- Rezervasyon şu durumlarda "hazır" olur ve bildirim gider: iade, yeni nüsha, nüshanın rafa ya da kayba geçmesi,
  ayrılmış nüshanın boşa çıkması, hazır rezervasyonun iptali. Bildirim veritabanı kaydı bittikten sonra gönderilir.
  Gönderilemese bile işlem başarılı sayılır.
- Bağlantı koparsa ön yüz 1, 2, 4, 8 … en çok 30 saniye arayla yeniden dener. Çıkışta bağlantı kapanır.
- Yeni paket yok: sunucu tarafında `uvicorn[standard]` ile gelen `websockets`, tarayıcıda yerleşik `WebSocket` kullanılır.

**Testler:** `python -m pytest -q tests/test_ws_bildirim.py` (15 test).

### E2: docker compose ile dağıtım

Tek komutla üç parça ayağa kalkar: sunucu (FastAPI), nginx'in sunduğu derlenmiş istemci ve veritabanının durduğu kalıcı
hacim (volume). Python ya da Node kurmak gerekmez, Docker Desktop yeter.

1. Docker Desktop'ı açın.
2. `sunucu/.env` dosyası gerekir (normal kurulumdaki 2. adımla aynı dosya; varsa bu adımı atlayın, `copy` üzerine
   yazar). Yoksa oluşturun; Python kurulu değilse anahtarı Docker'la üretebilirsiniz:

   ```powershell
   copy sunucu\.env.example sunucu\.env
   docker run --rm python:3.12-slim python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

   Çıkan değeri `sunucu\.env` içinde `SECRET_KEY=` satırına yapıştırın.
3. Normal yoldan çalışan sunucu ve `npm run dev` açıksa kapatın (aynı portları kullanırlar).
4. Proje kökünde:

   ```powershell
   docker compose up --build
   ```

   İlk derleme, imajlar ve paketler indirildiği için birkaç dakika sürebilir.
5. Tarayıcıda `http://localhost:5173` açın. Hesaplar "Hızlı deneme"dekilerle aynı. API `http://127.0.0.1:8000`,
   belgeler `http://127.0.0.1:8000/docs`.

**Neler denenebilir?**

- Giriş, katalog, sayfa yenileme (ör. Hesabım'dayken F5): normal kurulumdaki gibi çalışır.
- E1 bildirimi: yukarıdaki E1 adımları aynen geçerlidir (öğrenci 260001, kütüphaneci `B001-1`'i iade alır).
- **Veri kalıcı:** pencerede Ctrl+C ya da başka bir pencerede `docker compose down`, sonra yeniden `docker compose up`.
  Sunucu kaydında "tohumlama ATLANDI" görünür; iadeler ve rezervasyonlar yerinde durur.
- **Sıfırdan başlamak:** `docker compose down -v` hacmi de siler. Sonraki `docker compose up` örnek veriyi yeniden yükler.
- **`.env` yoksa:** sunucu "HATA: SECRET_KEY yok. sunucu/.env dosyasi bulunamadi …" yazıp kapanır, istemci başlamaz.

**Nasıl çalışır?**

- `sunucu/Dockerfile`: `python:3.12-slim` üzerine `requirements.txt` kurulur (test paketleri girmez). Uygulama root
  olmayan bir kullanıcıyla, `--reload` olmadan çalışır. Saat dilimi Türkiye'dir (`TZ=Europe/Istanbul`). Her açılışta önce
  `python -m app.tohum` çalışır; veritabanında veri varsa hiçbir şeyi silmeden atlar.
- `istemci/Dockerfile` iki aşamalıdır: `node:24-alpine` içinde `npm ci` ve `npm run build`; sonra yalnız derlenmiş
  `dist/` dosyaları `nginx:1.30-alpine` imajına kopyalanır. Node ve kaynak kod son imaja girmez.
- `istemci/nginx.conf`: nginx yalnız derlenmiş dosyaları sunar. `/hesabim` gibi bir yol yenilenince `index.html` döner,
  yolu React Router çözer. Tarayıcı API'ye normal kurulumdaki gibi doğrudan `http://127.0.0.1:8000`'den gider
  (`TABAN_URL`); bu yüzden uygulama kodu değişmedi.
- `docker-compose.yml`:
  - `SECRET_KEY` çalışırken `sunucu/.env`'den okunur (`env_file`); imaja ve depoya yazılmaz.
  - Veritabanı `veri` adlı hacimdedir (`/uygulama/veri/kutuphane.db`). Normal kurulumdaki `sunucu/kutuphane.db` ile
    ilgisi yoktur, ona dokunmaz.
  - Portlar yalnız bu bilgisayara açılır (`127.0.0.1:5173` → nginx, `127.0.0.1:8000` → sunucu).
  - İstemci, sunucu hazır olunca (sağlık denetimi) başlar.
- `.dockerignore` dosyaları `.env`, `*.db`, `.venv`, `node_modules` ve testlerin imaja girmesini engeller.

### E4: Katalog metin araması

**Tarayıcıda (giriş gerekmez):**

1. Katalogdaki arama kutusuna `kurk`, `CALIKUSU` ya da `ince memed` yazıp "Ara"ya basın.
2. Kürk Mantolu Madonna, Çalıkuşu ve İnce Memed bulunur. Arama, Türkçe harfleri ve büyük/küçük harfi eşit sayar.
3. Arama varken bir kategori düğmesine basın: arama korunur. Sonuç çoksa sayfalama da aramayla birlikte çalışır.
4. "Aramayı temizle" aramayı kaldırır.

**API ile:**

- `GET /kitaplar?q=kurk`
- `GET /kitaplar?q=a&kategori=Roman&sayfa=1&boyut=5`
- 100 karakterden uzun `q` → 422.

**Testler:** `python -m pytest -q tests/test_arama.py` (11 test).

### E5: Süre uzatma

1. `260001` / `uye123` ile giriş yapın ve Hesabım'ı açın.
2. **Kürk Mantolu Madonna** kartına tıklayın. Ödünç ekranı (`/hesabim/oduncler/:id`) açılır.
3. "Süreyi uzat"a basın ve onay penceresini kabul edin. Son iade tarihi **mevcut son iade tarihinden** 7 gün ileri
   gider: alıştan itibaren toplam 21 gün.
4. Düğme artık kapalıdır. Bir ödünç yalnız bir kez uzatılır; sunucu ikinci denemeye 409 "Bu ödünç zaten bir kez
   uzatıldı" der.

**Uzatılamayan durumlar:**

- **Zamanın Kısa Tarihi** (260001, gecikmiş): düğme kapalı, yanında açıklama var. Sunucu: 409 "Süresi geçmiş ödünç
  uzatılamaz, kitabı kütüphaneye götür".
- **Tutunamayanlar** (`260002` ile giriş): kitabı 260001 bekliyor. Sunucu: 409 "Bu kitabı bekleyen var, süre uzatılamaz".
- Başkasının ödüncü 403, iade edilmiş ödünç 409 döner.

**Testler:** `python -m pytest -q tests/test_oduncler.py -k uzat` (8 test).

### E3: Güvenlik sertleştirme

**1. Girişte hız sınırı.** Aynı IP ve aynı kullanıcı adıyla dakikada en çok 5 giriş denemesi yapılır.

1. Giriş sayfasında Öğrenci Girişi'ni seçin, `260001` ve yanlış bir şifreyle 5 kez deneyin: her seferinde "Öğrenci
   numarası ya da şifre hatalı." görünür.
2. 6. denemede (şifre doğru olsa bile) "Çok fazla deneme yaptın, biraz sonra tekrar dene." görünür. Sunucu 429 ve
   `Retry-After` başlığıyla kaç saniye beklemek gerektiğini söyler.
3. Aynı tarayıcıdan `260002` / `uye123` ile girmeyi deneyin: giriş olur. Sayaç IP ile kullanıcı adının ikilisine göre
   tutulur; kampüste aynı ağdaki öğrenciler birbirini kilitlemez.
4. Bir dakika sonra `260001` yeniden girebilir.

Sınır ve pencere `.env`'deki `HIZ_SINIRI_MAX_DENEME` ve `HIZ_SINIRI_PENCERE_SANIYE` ile değiştirilir. Sayaç bellekte
tutulur, sunucu yeniden başlayınca sıfırlanır.

**2. Güvenlik başlıkları.** Her API cevabında altı başlık var:
`Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`,
`Strict-Transport-Security`.

- Tarayıcıda: geliştirici araçları (F12) → Network → bir API isteğine (ör. `kitaplar`) tıklayın → Response Headers.
- PowerShell'de: `curl.exe -s -D - -o NUL http://127.0.0.1:8000/kitaplar`
  (`curl` değil `curl.exe` yazın; Windows PowerShell'de `curl` başka bir komutun takma adıdır).

**Neden `/docs`'ta CSP yok?** `/docs` (Swagger) ve `/redoc` sayfaları dosyalarını başka bir siteden (CDN) yükler ve
satır içi script çalıştırır. Bizim CSP'miz (`default-src 'self'; script-src 'self'`) bunları engellediği için sayfa boş
kalırdı. Bu yüzden yalnız `/docs`, `/docs/oauth2-redirect` ve `/redoc` CSP'siz; öteki beş başlık orada da var.
`/openapi.json` dahil bütün API cevaplarında CSP var.

**3. Arama uzunluk sınırı.** `GET /kitaplar?q=` en çok 100 karakter kabul eder; 101 karakter 422 döner. Katalogdaki
arama kutusu da 100 karakterden fazlasını yazdırmaz.

**Testler:** `python -m pytest -q tests/test_guvenlik_e3.py` (9 test). Arama sınırı `tests/test_arama.py`'de.

## Bilinen sınırlar

- **Hazır rezervasyonun süresi yok.**
  - Nüsha bir öğrenciye ayrılınca, öğrenci alana ya da iptal edene kadar bekler.
  - Kütüphaneci başkasının rezervasyonunu iptal edemez.
- **Canlı bildirim (E1) bellekte, tek süreçte tutulur.**
  - Bildirim yalnız o anda açık sekmeye gider; öğrenci bağlı değilse sonradan yeniden gönderilmez. Öğrenci
    Hesabım'da "Hazır"ı görür.
  - Sunucu birden çok süreçle çalıştırılırsa her süreç yalnız kendi bağlantılarını bilir (hız sınırı sayacı gibi).
- **Şifre değişince eski token'lar süresi dolana kadar geçerli kalır.**
  - JWT durumsuzdur; refresh token yok, süre dolunca yeniden giriş yapılır.
  - Geçici şifreyle giren öğrenci şifresini değiştirmeye zorlanmaz.
  - Personel şifresi uygulamadan yenilenmez.
- **Okur Ligi, okuma hedefi ve rozetler:**
  - Her istekte ödünçlerden hesaplanır; yalnız katılım ve aylık hedef saklanır.
  - Geçen ayın sıralaması da bugünkü katılımcılarla hesaplanır.
  - Tarihler saat dilimsiz saklandığı için sunucunun Türkiye saatinde çalıştığı varsayılır (Docker'da
    `TZ=Europe/Istanbul` ile sağlanır).
- **Hız sınırı tek süreçte, bellekte tutulur.** Sunucu yeniden başlayınca sıfırlanır; çok farklı IP'den yapılan
  dağıtık deneme bu yöntemle durmaz. `Strict-Transport-Security` yalnız HTTPS'te etkilidir, yerelde bir şey değiştirmez.
  Docker'da sunucu bütün istekleri Docker ağının adresinden (ör. `172.18.0.1`) görür; sayaç orada pratikte yalnız
  kullanıcı adına göre çalışır.
- **Token tarayıcıda `localStorage`'da saklanır.** Sayfa yenilenince oturum korunsun diye böyle yapıldı. React metni
  kaçışlı basar ve `dangerouslySetInnerHTML` kullanılmaz, ama XSS riski raporda belirtildi.
- **Kategoriler ön yüzde sabit bir listedir** (`istemci/src/kategoriler.ts`). `/docs`'tan listede olmayan kategoriyle
  eklenen kitap, katalog filtresinde seçilemez.
- **Katalog toplam kitap sayısını döndürmez.** Son sayfa tam 20 kitapsa "Sonraki" açık kalır, sonraki sayfada "Bu sayfada
  kitap yok." yazar.
- **Kütüphaneci paneli ödünçleri sayfalamadan ister.** Arama ön yüzde yapılır; ödünç sayısı çok büyürse sayfalama
  gerekir.
- **`npm audit`:** `react-router` 8.3.1 ve `source-map-js` için yüksek önemli uyarılar var. Ders kodunun sürümlerinde
  kalındı ve `npm audit fix` çalıştırılmadı. `react-router` açıklarının çoğu sunucu tarafı render'la ilgili; projede
  SSR yok. `source-map-js` yalnız derleme aracı.
- **E2 (docker compose) yerel deneme içindir.**
  - HTTPS yok. nginx yalnız siteyi sunar, API'yi aktarmaz; tarayıcı API'ye `127.0.0.1:8000`'den gider.
  - Docker'daki veritabanı (hacim) normal kurulumdaki `sunucu/kutuphane.db`'den ayrıdır; ikisi birbirini görmez.
- Ödevdeki beş ek puan maddesinin hepsi (E1–E5) yapıldı (yukarıda).
