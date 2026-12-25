"""Profildeki fakülte, bölüm ve sınıf seçenekleri: TEK yerde, sabit liste.

Doğrulama (`modeller.ProfilGuncelle`) ve girişsiz `GET /secenekler` uç noktası
bu dosyayı okur; ön yüz listeyi o uç noktadan alır, kendi kopyasını tutmaz.
Veritabanında tablo yok: liste nadiren değişir, değişirse burası düzenlenir.
"""

# Fakülte adı → bölümleri (ekrandaki sırayla)
FAKULTELER: dict[str, list[str]] = {
    "Mühendislik Fakültesi": [
        "Bilgisayar Mühendisliği",
        "Elektrik-Elektronik Mühendisliği",
        "Endüstri Mühendisliği",
        "İnşaat Mühendisliği",
        "Makine Mühendisliği",
    ],
    "Fen Edebiyat Fakültesi": [
        "Matematik",
        "Fizik",
        "Kimya",
        "Biyoloji",
        "Türk Dili ve Edebiyatı",
        "Tarih",
    ],
    "İktisadi ve İdari Bilimler Fakültesi": [
        "İşletme",
        "İktisat",
        "Kamu Yönetimi",
        "Uluslararası İlişkiler",
        "Maliye",
    ],
    "Eğitim Fakültesi": [
        "Sınıf Öğretmenliği",
        "İngilizce Öğretmenliği",
        "Matematik Öğretmenliği",
        "Okul Öncesi Öğretmenliği",
        "Rehberlik ve Psikolojik Danışmanlık",
    ],
    "Sağlık Bilimleri Fakültesi": [
        "Hemşirelik",
        "Fizyoterapi ve Rehabilitasyon",
        "Beslenme ve Diyetetik",
        "Ebelik",
        "Sağlık Yönetimi",
    ],
    "Güzel Sanatlar Fakültesi": [
        "Resim",
        "Grafik Tasarım",
        "Müzik",
        "İç Mimarlık",
        "Seramik",
    ],
}

SINIFLAR: list[str] = [
    "Hazırlık",
    "1. sınıf",
    "2. sınıf",
    "3. sınıf",
    "4. sınıf",
    "Yüksek lisans",
    "Doktora",
]
