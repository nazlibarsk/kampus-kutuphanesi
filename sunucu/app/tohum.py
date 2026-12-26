"""Örnek veri yükleyen tohumlama betiği (ödev §7 O9).

Çalıştırma: `python -m app.tohum` (sunucu/ klasöründen, .venv etkinken).

Veritabanında herhangi bir kullanıcı ya da kitap varsa HİÇBİR ŞEY yapmaz:
var olan veriyi silmez, ikinci çalıştırmada hata vermez. Baştan yüklemek için
sunucuyu durdurup kutuphane.db dosyasını elle silin.
"""

from datetime import datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.guvenlik import sifre_ozetle
from app.okur_ligi import ay_basi, onceki_ay_basi
from app.orm_modeller import KitapDB, KullaniciDB, NushaDB, OduncDB, RezervasyonDB
from app.veritabani import Base, SessionLocal, engine

# (başlık, yazar, yayın yılı, kategori). 28 kitap: boyut=20 ile katalog 2 sayfa olur.
# "Bilgisayar & Yazılım": ödev §1.7 Adım 4'teki & tuzağını ön yüzde görünür kılar.
KITAPLAR = [
    ("Tutunamayanlar", "Oğuz Atay", 1972, "Roman"),
    ("Kürk Mantolu Madonna", "Sabahattin Ali", 1943, "Roman"),
    ("İnce Memed", "Yaşar Kemal", 1955, "Roman"),
    ("Saatleri Ayarlama Enstitüsü", "Ahmet Hamdi Tanpınar", 1961, "Roman"),
    ("Huzur", "Ahmet Hamdi Tanpınar", 1949, "Roman"),
    ("Aylak Adam", "Yusuf Atılgan", 1959, "Roman"),
    ("Çalıkuşu", "Reşat Nuri Güntekin", 1922, "Roman"),
    ("Suç ve Ceza", "Fyodor Dostoyevski", 1866, "Roman"),
    ("Sefiller", "Victor Hugo", 1862, "Roman"),
    ("Zamanın Kısa Tarihi", "Stephen Hawking", 1988, "Bilim"),
    ("Kozmos", "Carl Sagan", 1980, "Bilim"),
    ("Gen Bencildir", "Richard Dawkins", 1976, "Bilim"),
    ("Türlerin Kökeni", "Charles Darwin", 1859, "Bilim"),
    ("Evrenin Zarafeti", "Brian Greene", 1999, "Bilim"),
    ("Nutuk", "Mustafa Kemal Atatürk", 1927, "Tarih"),
    ("Osmanlı İmparatorluğu Klasik Çağ", "Halil İnalcık", 1973, "Tarih"),
    ("Tüfek, Mikrop ve Çelik", "Jared Diamond", 1997, "Tarih"),
    ("Sapiens", "Yuval Noah Harari", 2011, "Tarih"),
    ("Bizans Devleti Tarihi", "Georg Ostrogorsky", 1940, "Tarih"),
    ("Temiz Kod", "Robert C. Martin", 2008, "Bilgisayar & Yazılım"),
    ("Pragmatik Programcı", "Andrew Hunt, David Thomas", 1999, "Bilgisayar & Yazılım"),
    ("Algoritmalara Giriş", "Thomas H. Cormen vd.", 1990, "Bilgisayar & Yazılım"),
    ("Bilgisayar Ağları", "Andrew S. Tanenbaum", 1981, "Bilgisayar & Yazılım"),
    ("Tasarım Kalıpları", "Erich Gamma vd.", 1994, "Bilgisayar & Yazılım"),
    ("Memleketimden İnsan Manzaraları", "Nazım Hikmet", 1966, "Şiir"),
    ("Otuz Beş Yaş", "Cahit Sıtkı Tarancı", 1946, "Şiir"),
    ("Garip", "Orhan Veli Kanık", 1941, "Şiir"),
    ("Kendi Gök Kubbemiz", "Yahya Kemal Beyatlı", 1961, "Şiir"),
]

# Kitap tanıtımları (isteğe bağlı `ozet` alanı). Paragraflar boş satırla ayrılır;
# ön yüz paragrafları bu boş satırlardan böler. Metinler özgündür, sonu söylemez.
OZETLER = {
    "Tutunamayanlar": (
        "Turgut Özben, arkadaşı Selim Işık'ın ölümünden sonra onun ardında bıraktığı yazıların "
        "peşine düşer. Bu iz sürme, düzenli hayatından adım adım uzaklaşan Turgut'un kendisiyle "
        "yüzleşmesine dönüşür.\n\n"
        "Roman günlükler, mektuplar, şiirler ve iç konuşmalarla parçalı bir yapı kurar. Kalabalığa "
        "uymayan, \"tutunamayan\" insanların yalnızlığını hem acı hem de bol mizahla anlatır.\n\n"
        "Türk edebiyatında modern romanın dönüm noktalarından biri sayılır."
    ),
    "Kürk Mantolu Madonna": (
        "Ankara'da bir şirkette çalışan sessiz Raif Efendi'nin hayatı, bir defterle bambaşka bir yüzünü "
        "gösterir. Defterde gençliğinde Berlin'de geçirdiği yıllar ve orada tanıdığı bir kadınla "
        "yaşadıkları anlatılır.\n\n"
        "Bir sergide gördüğü kürk mantolu kadın portresi, içine kapanık Raif'in hayatındaki en "
        "derin bağın başlangıcı olur. Roman, sevgiyi, yalnızlığı ve insanın içini başkasına açabilmesinin "
        "zorluğunu yalın bir dille işler."
    ),
    "İnce Memed": (
        "Toros dağlarının eteğindeki bir köyde büyüyen Memed, köyün ağası Abdi Ağa'nın zulmü altında "
        "ezilen yoksul bir çocuktur. Baskıya daha fazla dayanamayınca dağa çıkar ve eşkıya olur.\n\n"
        "Roman, Çukurova'nın toprağını, insanını ve doğasını canlı betimlemelerle anlatır. Haksızlığa "
        "karşı başkaldırı, adalet arayışı ve halkın umudu kitabın temel konularıdır.\n\n"
        "Dört ciltlik dizinin ilk kitabıdır ve pek çok dile çevrilmiştir."
    ),
    "Saatleri Ayarlama Enstitüsü": (
        "Hayri İrdal, saatlere meraklı ama hayatta pek bir şey başaramamış bir adamdır. Halit Ayarcı "
        "adlı girişken biriyle tanışınca ikisi, şehirdeki saatleri ayarlamak için bir enstitü kurar.\n\n"
        "Kitap, bürokrasiyi, gösteriş merakını ve eskiyle yeni arasında bocalayan bir toplumu ince "
        "bir alayla anlatır. Komik olaylar, zaman ve değişim üzerine ciddi soruları gizler."
    ),
    "Huzur": (
        "İkinci Dünya Savaşı'nın arifesinde İstanbul'da geçen roman, genç Mümtaz ile Nuran'ın aşkını "
        "anlatır. Boğaz'ın semtleri, eski musiki ve şiir bu aşkın arka planını oluşturur.\n\n"
        "Kitap dört bölümde farklı karakterlerin bakışına yer verir. Bireysel mutluluk ile toplumun "
        "geçirdiği değişim arasındaki gerilim, Tanpınar'ın şiirli diliyle işlenir."
    ),
    "Aylak Adam": (
        "C., İstanbul sokaklarında amaçsızca dolaşan, çevresindeki insanlara yabancılaşmış genç bir "
        "adamdır. Hayatını anlamlı kılacak, adını \"O\" diye andığı kadını aramaktadır.\n\n"
        "Roman, kalabalık şehirde yalnız kalan bireyin iç dünyasını sade ve kısa cümlelerle anlatır. "
        "Türk edebiyatında modern bireyi ele alan ilk örneklerden biri kabul edilir."
    ),
    "Çalıkuşu": (
        "Feride, İstanbul'da büyümüş, yerinde duramayan neşeli bir genç kızdır. Kırgın bir şekilde "
        "evinden ayrılır ve Anadolu'da öğretmenlik yapmaya karar verir.\n\n"
        "Kasabadan kasabaya giden Feride, farklı insanlarla tanışır ve hayatın zorluklarıyla "
        "karşılaşır. Roman, bir genç kadının kendi ayakları üzerinde durma çabasını ve dönemin "
        "Anadolu'sunu anlatır."
    ),
    "Suç ve Ceza": (
        "Petersburg'da yoksulluk içinde yaşayan eski öğrenci Raskolnikov, \"olağanüstü\" insanların "
        "kuralları çiğneme hakkı olduğuna kendini inandırır. Bu düşünceyle tefeci bir kadını öldürür.\n\n"
        "Roman, cinayetten sonra Raskolnikov'un yaşadığı vicdan azabını, korkuyu ve iç çatışmayı "
        "izler. Polis müfettişi Porfiri ile aralarındaki gerilim kitabın en akılda kalan bölümlerindendir.\n\n"
        "Ahlak, suçluluk ve insanın kendini aklama çabası üzerine bir klasiktir."
    ),
    "Sefiller": (
        "Bir somun ekmek çaldığı için yıllarca hapis yatan Jean Valjean, serbest kalınca yeni bir "
        "hayat kurmaya çalışır. Ancak geçmişi ve onu bırakmayan müfettiş Javert peşini bırakmaz.\n\n"
        "Roman, 19. yüzyıl Fransa'sında yoksulluğu, adaletsizliği ve merhameti geniş bir karakter "
        "kadrosuyla anlatır. Fantine ve küçük Cosette'in hikâyeleri Valjean'ınkiyle iç içe geçer."
    ),
    "Zamanın Kısa Tarihi": (
        "Evren nasıl başladı, zamanın bir başlangıcı var mı, kara delikler neyi gizler? Stephen "
        "Hawking bu soruları matematik bilmeyen okur için açıklar.\n\n"
        "Kitap; büyük patlama, görelilik, kuantum kuramı ve kara delikler gibi konuları formül "
        "kullanmadan anlatır. Yayımlandığında çok satan bir popüler bilim kitabı olmuştur."
    ),
    "Kozmos": (
        "Carl Sagan, evrenin büyüklüğünü ve insanın bu evrendeki yerini meraklı bir okur için anlatır. "
        "Kitap, aynı adlı televizyon dizisiyle birlikte hazırlanmıştır.\n\n"
        "Yıldızların oluşumundan gezegenlere, yaşamın kökeninden bilim tarihindeki önemli kişilere kadar "
        "geniş bir yolculuk sunar. Bilimsel düşüncenin değerini sade ve heyecanlı bir dille savunur."
    ),
    "Gen Bencildir": (
        "Richard Dawkins, evrime bireyin ya da türün değil, genlerin gözünden bakmayı önerir. Canlılar, "
        "bu bakışa göre genlerin kendilerini kopyalamak için kullandığı taşıyıcılardır.\n\n"
        "Kitap, bencil genlerin nasıl olup da iş birliği ve özveri gibi davranışlar ortaya "
        "çıkarabildiğini örneklerle açıklar. \"Mem\" kavramı da ilk kez bu kitapta ortaya atılmıştır."
    ),
    "Türlerin Kökeni": (
        "Charles Darwin, türlerin değişmez olmadığını, zaman içinde doğal seçilimle değiştiğini öne "
        "sürer. Bu kitap, biyolojinin temel kuramlarından birini geniş bir kitleye tanıtmıştır.\n\n"
        "Darwin, evcil hayvanlardan, fosillerden ve canlıların coğrafi dağılımından topladığı "
        "gözlemlerle kuramını destekler. Yayımlandığı dönemde büyük tartışmalara yol açmıştır."
    ),
    "Evrenin Zarafeti": (
        "Brian Greene, fizikteki en büyük sorunlardan birini anlatır: görelilik ile kuantum kuramını "
        "nasıl bir araya getirebiliriz? Kitap, bu soruya aday bir yanıt olan sicim kuramını tanıtır.\n\n"
        "Ek boyutlar ve titreşen sicimler gibi zor fikirler günlük hayattan benzetmelerle açıklanır. "
        "Formül bilmeyen okur için yazılmıştır."
    ),
    "Nutuk": (
        "Mustafa Kemal Atatürk'ün 1927'de Cumhuriyet Halk Fırkası kurultayında okuduğu uzun konuşmadır. "
        "1919'da Samsun'a çıkıştan başlayarak Kurtuluş Savaşı'nı ve Cumhuriyet'in kuruluşunu anlatır.\n\n"
        "Konuşma, olayları belgelerle destekler; kitabın ekinde telgraflar ve yazışmalar yer alır. "
        "Dönemin siyasi tartışmalarını Atatürk'ün bakış açısından aktarır."
    ),
    "Osmanlı İmparatorluğu Klasik Çağ": (
        "Halil İnalcık, Osmanlı Devleti'nin kuruluşundan 1600'lere kadar süren dönemini anlatır. "
        "Kitap, devletin nasıl büyüdüğünü ve nasıl yönetildiğini açık bir dille özetler.\n\n"
        "Siyasi olayların yanında toprak düzeni, ekonomi, din ve kültür hayatı da ele alınır. "
        "Osmanlı tarihine giriş için sık önerilen temel eserlerdendir."
    ),
    "Tüfek, Mikrop ve Çelik": (
        "Neden bazı toplumlar diğerlerini fethetti de tersi olmadı? Jared Diamond, bu soruyu ırk ya da "
        "zekâ farkıyla değil, coğrafya ve çevre koşullarıyla yanıtlamaya çalışır.\n\n"
        "Tarımın başladığı yerler, evcilleştirilebilen hayvanlar ve salgın hastalıklar kitabın ana "
        "konularıdır. Tarih, biyoloji ve coğrafyayı birleştiren geniş bir anlatı sunar."
    ),
    "Sapiens": (
        "Yuval Noah Harari, Homo sapiens'in sıradan bir canlıdan dünyaya hâkim bir türe nasıl "
        "dönüştüğünü anlatır. Kitap, insanlık tarihini birkaç büyük dönüm noktası üzerinden özetler.\n\n"
        "Bilişsel devrim, tarım devrimi ve bilimsel devrim kitabın ana bölümleridir. Para, din ve "
        "devlet gibi insanların ortak inandığı kavramların toplumları nasıl bir arada tuttuğu sorgulanır."
    ),
    "Bizans Devleti Tarihi": (
        "Georg Ostrogorsky, Bizans İmparatorluğu'nun yüzyıllar süren tarihini baştan sona ele alır. "
        "Kitap, Bizans tarihi alanında uzun süre temel kaynak olarak kullanılmıştır.\n\n"
        "Siyasi olayların yanında devlet yönetimi, ordu ve toprak düzenindeki değişimler de anlatılır. "
        "Akademik bir eserdir; konuya ilgi duyan okur için ayrıntılı bir başvuru kitabıdır."
    ),
    "Temiz Kod": (
        "Robert C. Martin, çalışan kod ile okunabilir kod arasındaki farkı anlatır. Kitap, yazılımcılara "
        "başkalarının kolayca anlayıp değiştirebileceği kod yazmayı öğretmeyi amaçlar.\n\n"
        "Anlamlı isimler, kısa fonksiyonlar, yorumlar, hata yönetimi ve testler üzerine somut "
        "öneriler verir. Kötü kodun nasıl iyileştirileceği örnekler üzerinden gösterilir."
    ),
    "Pragmatik Programcı": (
        "Andrew Hunt ve David Thomas, iyi bir yazılımcı olmanın yalnız dil bilgisiyle değil, "
        "alışkanlıklarla ilgili olduğunu anlatır. Kitap, kısa bölümler hâlinde pratik öğütler sunar.\n\n"
        "Tekrardan kaçınma, küçük adımlarla ilerleme, araçlarını iyi tanıma ve işinin sorumluluğunu "
        "alma gibi konular işlenir. Deneyim düzeyi ne olursa olsun yazılımcılara hitap eder."
    ),
    "Algoritmalara Giriş": (
        "Algoritmalar ve veri yapıları üzerine kapsamlı bir ders kitabıdır. Sıralama, arama, çizgeler "
        "ve dinamik programlama gibi temel konuları sistemli biçimde anlatır.\n\n"
        "Her algoritma sözde kodla verilir ve çalışma süresi matematiksel olarak incelenir. "
        "Üniversitelerde ders kitabı ve başvuru kaynağı olarak yaygın biçimde kullanılır."
    ),
    "Bilgisayar Ağları": (
        "Andrew S. Tanenbaum, bilgisayarların birbirleriyle nasıl haberleştiğini katman katman anlatır. "
        "Kitap, ağ derslerinde yaygın olarak okutulan bir ders kitabıdır.\n\n"
        "Fiziksel bağlantıdan uygulama katmanına kadar her katmanın görevi ve kullanılan protokoller "
        "örneklerle açıklanır. İnternetin işleyişini anlamak isteyenler için sağlam bir temel sunar."
    ),
    "Tasarım Kalıpları": (
        "Nesne yönelimli yazılımda sık karşılaşılan sorunlara tekrar kullanılabilir çözümler sunan "
        "bir kitaptır. Yazarlar, deneyimli tasarımcıların kullandığı 23 kalıbı adlandırıp tanımlar.\n\n"
        "Kalıplar oluşturucu, yapısal ve davranışsal olmak üzere üç gruba ayrılır. Her kalıbın amacı, "
        "yapısı ve ne zaman kullanılacağı örneklerle anlatılır."
    ),
    "Memleketimden İnsan Manzaraları": (
        "Nazım Hikmet'in uzun destansı şiiridir. Farklı yerlerden ve farklı hayatlardan insanların "
        "hikâyeleri, bir yolculuk boyunca birbirine eklenerek anlatılır.\n\n"
        "Şiir; işçiler, köylüler, askerler ve mahkûmlar gibi sıradan insanların gözünden bir dönemin "
        "Türkiye'sini resmeder. Şair, eseri hapiste yazmış; kitap ölümünden sonra yayımlanmıştır."
    ),
    "Otuz Beş Yaş": (
        "Cahit Sıtkı Tarancı'nın şiir kitabıdır ve adını en bilinen şiirinden alır. Şiirlerde geçip "
        "giden zaman, yaşlanma ve ölüm duygusu öne çıkar.\n\n"
        "Şair, ölçülü ve kafiyeli bir şiiri sade bir dille yazar. Hayata duyulan sevgi ile ölüm "
        "düşüncesi arasındaki gerilim, şiirlerin ortak havasını oluşturur."
    ),
    "Garip": (
        "Orhan Veli Kanık, Melih Cevdet Anday ve Oktay Rifat'ın şiirlerini bir araya getiren kitaptır. "
        "Türk şiirinde ölçüyü, kafiyeyi ve süslü dili bırakan yeni bir anlayışın başlangıcı sayılır.\n\n"
        "Kitabın önsözü, şiirin günlük konuşma diliyle ve sıradan insanın hayatıyla yazılması "
        "gerektiğini savunur. Bu akım, kitabın adıyla Garip akımı olarak anılır."
    ),
    "Kendi Gök Kubbemiz": (
        "Yahya Kemal Beyatlı'nın şiirlerinin şairin ölümünden sonra toplandığı kitaptır. Şiirlerde "
        "İstanbul, tarih ve geçmişin hatırası ön plandadır.\n\n"
        "Şair, aruz ölçüsünü Türkçenin doğal söyleyişine uyduran bir dil kullanır. Eski ile yeniyi "
        "bağlama çabası, şiirlerin ortak düşüncesidir."
    ),
}

# Bazı kitapların nüsha sayısı bilerek sabit; diğerleri 1-3 arası.
# Tutunamayanlar ve Sapiens tek nüshalı: nüsha ödünçte olunca rafta nüsha kalmaz.
# Aylak Adam da tek nüshalı: hazır rezervasyon örneği (aşağıda) o nüshaya ayrılır.
NUSHA_SAYISI = {"Tutunamayanlar": 1, "Sapiens": 1, "Huzur": 2, "Aylak Adam": 1}

# Yakında gelecek kitaplar (nüshasız): başlık, yazar, yıl, kategori, kaç gün sonra gelecek.
GELECEK_KITAPLAR = [
    ("Beyaz Kale", "Orhan Pamuk", 1985, "Roman", 10),
    ("Bir Bilim Adamının Romanı", "Oğuz Atay", 1975, "Roman", 17),
    ("Cesur Yeni Dünya", "Aldous Huxley", 1932, "Roman", -4),
]

# Okur Ligi örnek öğrencileri (uydurma; şifre uye123, e-posta example.com; hepsi sıralamada).
# Her öğrencinin kitapları ayrı ve tanıtım hesaplarının kitaplarıyla çakışmaz; hepsi iade edilmiş
# ödünç (aktif ödünç sınırı ve nüsha durumları değişmez).
# "gecen": geçen ay (gün, kitap): ayın 1'ine eklenen gün, 3 gün sonra iade.
# "bu": bu ay (alış oranı, iade oranı, kitap): ayın başından şu ana geçen sürenin oranı;
#       iade oranı None ise alındığı gün (30 dakika sonra) geri verildi, sayılmaz.
OKUR_LIGI_OGRENCILERI = [
    {"no": "260004", "ad": "Zeynep Arslan", "fakulte": "Fen Edebiyat Fakültesi", "bolum": "Fizik",
     "sinif": "2. sınıf",
     "gecen": [(3, "Suç ve Ceza"), (8, "Sefiller"), (14, "Kozmos"), (20, "Gen Bencildir")],
     "bu": [(0.05, 0.15, "Suç ve Ceza"), (0.1, 0.2, "Sefiller"), (0.2, 0.3, "Kozmos"),
            (0.3, 0.45, "Gen Bencildir"), (0.4, 0.55, "Nutuk")]},
    {"no": "260005", "ad": "Can Yılmaz", "fakulte": "Mühendislik Fakültesi",
     "bolum": "Makine Mühendisliği", "sinif": "4. sınıf",
     "gecen": [(1, "Türlerin Kökeni"), (4, "Evrenin Zarafeti"), (7, "Osmanlı İmparatorluğu Klasik Çağ"),
               (10, "Tüfek, Mikrop ve Çelik"), (13, "Bizans Devleti Tarihi")],
     "bu": [(0.1, 0.3, "Türlerin Kökeni"), (0.2, 0.4, "Evrenin Zarafeti"),
            (0.3, 0.6, "Tüfek, Mikrop ve Çelik"), (0.5, 0.8, "Bizans Devleti Tarihi")]},
    {"no": "260006", "ad": "Deniz Şahin", "fakulte": "Mühendislik Fakültesi",
     "bolum": "Bilgisayar Mühendisliği", "sinif": "1. sınıf",
     "gecen": [(2, "Pragmatik Programcı"), (6, "Algoritmalara Giriş"), (11, "Bilgisayar Ağları"),
               (17, "Tasarım Kalıpları")],
     "bu": [(0.15, 0.3, "Pragmatik Programcı"), (0.25, 0.4, "Algoritmalara Giriş"),
            (0.35, 0.5, "Bilgisayar Ağları"), (0.6, 0.75, "Tasarım Kalıpları")]},
    {"no": "260007", "ad": "Ayşe Nur Koç", "fakulte": "Eğitim Fakültesi",
     "bolum": "İngilizce Öğretmenliği", "sinif": "3. sınıf",
     "gecen": [(5, "Memleketimden İnsan Manzaraları"), (12, "Otuz Beş Yaş"), (22, "Garip")],
     "bu": [(0.2, 0.5, "Otuz Beş Yaş"), (0.4, 0.6, "Garip"), (0.7, 0.9, "Memleketimden İnsan Manzaraları")]},
    {"no": "260008", "ad": "Burak Çelik", "fakulte": "İktisadi ve İdari Bilimler Fakültesi",
     "bolum": "İktisat", "sinif": "2. sınıf",
     "gecen": [(9, "Çalıkuşu"), (18, "Kendi Gök Kubbemiz")],
     # Çalıkuşu iki kez alındı: aynı kitap bir sayılır.
     "bu": [(0.1, 0.2, "Çalıkuşu"), (0.3, 0.4, "Kendi Gök Kubbemiz"), (0.5, 0.7, "Çalıkuşu")]},
    {"no": "260009", "ad": "Ece Öztürk", "fakulte": "Güzel Sanatlar Fakültesi", "bolum": "Grafik Tasarım",
     "sinif": "Hazırlık",
     "gecen": [(15, "Saatleri Ayarlama Enstitüsü")],
     # İlk ödünç aynı gün geri verildi (sayılmaz), ikincisi sayılır.
     "bu": [(0.2, None, "Saatleri Ayarlama Enstitüsü"), (0.4, 0.8, "Saatleri Ayarlama Enstitüsü")]},
]


def tohum_verisi_ekle(db: Session) -> None:
    """Veritabanı BOŞSA hesapları, kitapları, nüshaları, ödünçleri ve bir
    rezervasyonu ekler; doluysa hiçbir şey yapmaz (hiçbir şey silinmez)."""
    dolu = (
        db.execute(select(KullaniciDB)).scalars().first() is not None
        or db.execute(select(KitapDB)).scalars().first() is not None
    )
    if dolu:
        print("Veritabanında zaten veri var, tohumlama ATLANDI (hiçbir şey silinmedi).")
        print("Baştan yüklemek için sunucuyu durdurup kutuphane.db dosyasını silin.")
        return

    simdi = datetime.now()

    # --- Hesaplar: her rolden (deneme hesapları README'de) ---
    # Personel e-posta adresiyle giriş yapar (kullanici_adi = e-posta; uydurma, example.com).
    kutuphaneci = KullaniciDB(kullanici_adi="kutuphaneci@example.com",
                              sifre_ozeti=sifre_ozetle("kutuphaneci123"),
                              rol="kutuphaneci", olusturma_zamani=simdi.isoformat(),
                              ad_soyad="Ayşe Demir")  # uydurma ad; öğrenci alanları boş
    # Öğrenciler öğrenci numarasıyla giriş yapar (kullanici_adi = ogrenci_no). Profilleri dolu
    # (ödünç alabilsinler). Numaralar ve bilgiler uydurmadır, e-postalar example.com.
    uye1 = KullaniciDB(kullanici_adi="260001", sifre_ozeti=sifre_ozetle("uye123"),
                       rol="uye", olusturma_zamani=simdi.isoformat(),
                       ad_soyad="Elif Kaya", ogrenci_no="260001",
                       fakulte="Mühendislik Fakültesi", bolum="Bilgisayar Mühendisliği",
                       sinif="3. sınıf", e_posta="elif.kaya@example.com",
                       siralamada=True,  # Okur Ligi'ne katılmış; 260002 katılmamış
                       aylik_hedef=5)  # okuma hedefi ayda 5 kitap; 260002'nin hedefi yok
    uye2 = KullaniciDB(kullanici_adi="260002", sifre_ozeti=sifre_ozetle("uye123"),
                       rol="uye", olusturma_zamani=simdi.isoformat(),
                       ad_soyad="Mert Aydın", ogrenci_no="260002",
                       fakulte="İktisadi ve İdari Bilimler Fakültesi", bolum="İşletme",
                       sinif="2. sınıf", e_posta="mert.aydin@example.com")
    db.add_all([kutuphaneci, uye1, uye2])

    # --- Kitaplar ve nüshalar (ISBN'ler örnektir, gerçek değildir) ---
    nushalar: dict[str, list[NushaDB]] = {}
    for sira, (baslik, yazar, yil, kategori) in enumerate(KITAPLAR, start=1):
        adet = NUSHA_SAYISI.get(baslik, sira % 3 + 1)
        kitap = KitapDB(baslik=baslik, yazar=yazar, isbn=f"978-000-000-{sira:03d}",
                        yayin_yili=yil, kategori=kategori, ozet=OZETLER.get(baslik))
        kitap.nushalar = [NushaDB(barkod=f"B{sira:03d}-{no}", durum="rafta")
                          for no in range(1, adet + 1)]
        db.add(kitap)
        nushalar[baslik] = kitap.nushalar

    # --- Yakında gelecek kitaplar: nüshasız, beklenen tarih tohumun çalıştığı güne göre.
    # Biri bilerek geçmişte (-4 gün): paneldeki kırmızı "Tarihi 4 gün geçti" görünsün
    # (tohum API'den geçmez; arayüzden geçmiş tarih girilemez, 422).
    bugun = simdi.date()
    for sira, (baslik, yazar, yil, kategori, kac_gun_sonra) in enumerate(GELECEK_KITAPLAR, start=1):
        db.add(KitapDB(baslik=baslik, yazar=yazar, isbn=f"978-000-001-{sira:03d}",
                       yayin_yili=yil, kategori=kategori,
                       beklenen_tarih=(bugun + timedelta(days=kac_gun_sonra)).isoformat()))

    # --- Farklı durumda nüshalar: bir kayıp (kitabın diğer nüshası rafta kalır) ---
    nushalar["Huzur"][0].durum = "kayip"

    # --- Ödünçler (her üyede en çok 2 aktif: limit 3'ün altında) ---
    def odunc_ekle(nusha: NushaDB, uye: KullaniciDB, kac_gun_once: int,
                   iade_kac_gun_once: int | None = None) -> None:
        alis = simdi - timedelta(days=kac_gun_once)
        iade_edildi = iade_kac_gun_once is not None
        db.add(OduncDB(
            nusha=nusha,
            kullanici=uye,
            alis_tarihi=alis.isoformat(),
            son_iade_tarihi=(alis + timedelta(days=14)).isoformat(),
            iade_tarihi=(simdi - timedelta(days=iade_kac_gun_once)).isoformat() if iade_edildi else None,
            durum="iade_edildi" if iade_edildi else "aktif",
        ))
        if not iade_edildi:
            nusha.durum = "oduncte"

    odunc_ekle(nushalar["Kürk Mantolu Madonna"][0], uye1, kac_gun_once=3)       # aktif
    odunc_ekle(nushalar["Zamanın Kısa Tarihi"][0], uye1, kac_gun_once=20)       # gecikmiş (6 gün)
    odunc_ekle(nushalar["İnce Memed"][0], uye1, kac_gun_once=40, iade_kac_gun_once=30)  # iade edildi
    odunc_ekle(nushalar["Tutunamayanlar"][0], uye2, kac_gun_once=5)             # aktif, rafta nüsha kalmadı
    odunc_ekle(nushalar["Sapiens"][0], uye2, kac_gun_once=16)                   # gecikmiş (2 gün), rafta kalmadı
    odunc_ekle(nushalar["Temiz Kod"][0], uye2, kac_gun_once=25, iade_kac_gun_once=12)   # iade edildi

    # --- Bekleyen rezervasyon: uye1, rafta nüshası olmayan Tutunamayanlar'ı bekliyor.
    # Sapiens bilerek rezervasyonsuz: ödevin kontrol noktasında üye onu rezerve eder.
    tutunamayanlar = nushalar["Tutunamayanlar"][0].kitap
    db.add(RezervasyonDB(kitap=tutunamayanlar, kullanici=uye1,
                         olusturma_zamani=(simdi - timedelta(days=2)).isoformat(), durum="bekliyor"))

    # --- Hazır rezervasyon, gerçek akışla: Aylak Adam'ın tek nüshası uye1'deydi; uye2 5 gün önce
    # sıraya girdi; uye1 dün iade etti → nüsha sıradaki ilk kişiye (uye2) ayrıldı. Sunucu iadede
    # aynısını yapar (Depo._siradakine_ayir); burada sonucu doğrudan yazılır.
    aylak_nusha = nushalar["Aylak Adam"][0]
    odunc_ekle(aylak_nusha, uye1, kac_gun_once=10, iade_kac_gun_once=1)  # iade edildi, nüsha rafta
    db.add(RezervasyonDB(kitap=aylak_nusha.kitap, kullanici=uye2, nusha=aylak_nusha,
                         olusturma_zamani=(simdi - timedelta(days=5)).isoformat(), durum="hazir"))

    # --- Okur Ligi: altı örnek öğrenci (260004-260009) ve iade edilmiş ödünçleri.
    # Tarihler ay başlarına göre: geçen ay sabit günlerde, bu ay "ay başından şu ana" sürenin
    # oranlarıyla (tohum ayın ilk günlerinde yüklenirse bu ayın sıralaması kısa kalır).
    gecen_ay_basi = datetime.combine(onceki_ay_basi(bugun), time(10, 0))
    bu_ay_basi = datetime.combine(ay_basi(bugun), time(0, 0))
    bu_ay_gecen = simdi - bu_ay_basi

    def iade_edilmis_odunc(baslik: str, ogrenci: KullaniciDB, alis: datetime, iade: datetime) -> None:
        db.add(OduncDB(nusha=nushalar[baslik][0], kullanici=ogrenci, alis_tarihi=alis.isoformat(),
                       son_iade_tarihi=(alis + timedelta(days=14)).isoformat(),
                       iade_tarihi=iade.isoformat(), durum="iade_edildi"))

    for bilgi in OKUR_LIGI_OGRENCILERI:
        ogrenci = KullaniciDB(kullanici_adi=bilgi["no"], sifre_ozeti=sifre_ozetle("uye123"), rol="uye",
                              olusturma_zamani=simdi.isoformat(), ad_soyad=bilgi["ad"],
                              ogrenci_no=bilgi["no"], fakulte=bilgi["fakulte"], bolum=bilgi["bolum"],
                              sinif=bilgi["sinif"], e_posta=f"ogrenci{bilgi['no']}@example.com",
                              siralamada=True)
        db.add(ogrenci)
        for gun, baslik in bilgi["gecen"]:
            alis = gecen_ay_basi + timedelta(days=gun)
            iade_edilmis_odunc(baslik, ogrenci, alis, alis + timedelta(days=3))
        for alis_orani, iade_orani, baslik in bilgi["bu"]:
            alis = bu_ay_basi + bu_ay_gecen * alis_orani
            iade = alis + timedelta(minutes=30) if iade_orani is None else bu_ay_basi + bu_ay_gecen * iade_orani
            iade_edilmis_odunc(baslik, ogrenci, alis, iade)

    db.commit()

    print(f"{len(db.execute(select(KullaniciDB)).scalars().all())} kullanıcı, "
          f"{len(db.execute(select(KitapDB)).scalars().all())} kitap, "
          f"{len(db.execute(select(NushaDB)).scalars().all())} nüsha, "
          f"{len(db.execute(select(OduncDB)).scalars().all())} ödünç, "
          f"{len(db.execute(select(RezervasyonDB)).scalars().all())} rezervasyon eklendi.")


if __name__ == "__main__":
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        tohum_verisi_ekle(db)
