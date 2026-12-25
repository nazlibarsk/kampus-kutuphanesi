"""Katalog metin araması (ek puan E4): GET /kitaplar?q=, başlık ve yazarda, kategori ve
sayfalamayla birlikte; büyük/küçük harf ve Türkçe harfler fark etmez."""

from app.arama import sade_metin

KITAPLAR = [
    # (başlık, yazar, kategori)
    ("İnce Memed", "Yaşar Kemal", "Roman"),
    ("Kürk Mantolu Madonna", "Sabahattin Ali", "Roman"),
    ("Çalıkuşu", "Reşat Nuri Güntekin", "Roman"),
    ("Kozmos", "Carl Sagan", "Bilim"),
    ("Sapiens", "Yuval Noah Harari", "Tarih"),
]


def _baslik(token):
    return {"Authorization": f"Bearer {token}"}


def _kitaplari_ekle(client, token, kitaplar=KITAPLAR):
    """Kitapları ekler; başlık → kimlik sözlüğü döner."""
    kimlikler = {}
    for sira, (baslik, yazar, kategori) in enumerate(kitaplar, start=1):
        cevap = client.post(
            "/kitaplar",
            json={"baslik": baslik, "yazar": yazar, "isbn": f"isbn-{sira}", "yayinYili": 1950, "kategori": kategori},
            headers=_baslik(token),
        )
        assert cevap.status_code == 201
        kimlikler[baslik] = cevap.json()["id"]
    return kimlikler


def _ara(client, **parametreler):
    cevap = client.get("/kitaplar", params=parametreler)
    assert cevap.status_code == 200
    return [k["baslik"] for k in cevap.json()]


def test_sade_metin_turkce_harfleri_sadelestirir():
    assert sade_metin("ÇĞIİÖŞÜ çğıiöşü") == "cgiiosu cgiiosu"
    assert sade_metin("Hâlâ Kâtip Îman Ûmit") == "hala katip iman umit"
    assert sade_metin(None) is None


def test_arama_baslikta_bulur(client, kutuphaneci_token):
    _kitaplari_ekle(client, kutuphaneci_token)
    assert _ara(client, q="Kozmos") == ["Kozmos"]
    assert _ara(client, q="pien") == ["Sapiens"]  # başlığın ortasında geçen


def test_arama_yazarda_bulur(client, kutuphaneci_token):
    _kitaplari_ekle(client, kutuphaneci_token)
    assert _ara(client, q="Sagan") == ["Kozmos"]
    assert _ara(client, q="harari") == ["Sapiens"]


def test_arama_turkce_harf_ve_buyuk_kucuk_harf_fark_etmez(client, kutuphaneci_token):
    _kitaplari_ekle(client, kutuphaneci_token)
    assert _ara(client, q="ince memed") == ["İnce Memed"]
    assert _ara(client, q="INCE") == ["İnce Memed"]
    assert _ara(client, q="İNCE") == ["İnce Memed"]
    assert _ara(client, q="kurk") == ["Kürk Mantolu Madonna"]
    assert _ara(client, q="KÜRK") == ["Kürk Mantolu Madonna"]
    assert _ara(client, q="çalıkuşu") == ["Çalıkuşu"]
    assert _ara(client, q="CALIKUSU") == ["Çalıkuşu"]
    assert _ara(client, q="yasar kemal") == ["İnce Memed"]  # yazarda da sade arama
    assert _ara(client, q="madonna sabahattin") == ["Kürk Mantolu Madonna"]  # başlık + yazar birlikte


def test_arama_kategori_ile_birlikte(client, kutuphaneci_token):
    _kitaplari_ekle(client, kutuphaneci_token)
    # "a" hemen hepsinde geçer; kategori yalnız Bilim'i bırakır
    assert _ara(client, q="a", kategori="Bilim") == ["Kozmos"]
    assert _ara(client, q="kozmos", kategori="Roman") == []


def test_arama_sayfalamayla_birlikte(client, kutuphaneci_token):
    _kitaplari_ekle(client, kutuphaneci_token)
    # Başlık ya da yazarda "e" geçen 3 kitap (Kürk… ve Kozmos'ta yok)
    hepsi = _ara(client, q="e")
    assert hepsi == ["İnce Memed", "Çalıkuşu", "Sapiens"]
    assert _ara(client, q="e", sayfa=1, boyut=2) == hepsi[:2]
    assert _ara(client, q="e", sayfa=2, boyut=2) == hepsi[2:]  # boyut'tan kısa: son sayfa


def test_arama_bulunamazsa_bos_liste(client, kutuphaneci_token):
    _kitaplari_ekle(client, kutuphaneci_token)
    assert _ara(client, q="olmayan kitap") == []


def test_bos_ve_bosluklu_q(client, kutuphaneci_token):
    _kitaplari_ekle(client, kutuphaneci_token)
    assert len(_ara(client, q="")) == len(KITAPLAR)  # boş q: bütün liste
    assert len(_ara(client, q="   ")) == len(KITAPLAR)  # yalnız boşluk da boş sayılır
    assert _ara(client, q="  kurk  ") == ["Kürk Mantolu Madonna"]  # baş/son boşluk silinir


def test_arama_101_karakter_422(client):
    assert client.get("/kitaplar", params={"q": "a" * 100}).status_code == 200
    assert client.get("/kitaplar", params={"q": "a" * 101}).status_code == 422


def test_arama_yuzde_ve_alt_cizgi_duz_karakter(client, kutuphaneci_token):
    """autoescape=True: % ve _ joker değil; yoksa "%50" "5050"yi, "a_b" "axb"yi de bulurdu."""
    _kitaplari_ekle(
        client,
        kutuphaneci_token,
        [("İndirim %50", "Yazar Bir", "Roman"), ("Sayı 5050", "Yazar İki", "Roman"),
         ("a_b", "Yazar Üç", "Roman"), ("axb", "Yazar Dört", "Roman")],
    )
    assert _ara(client, q="%50") == ["İndirim %50"]
    assert _ara(client, q="a_b") == ["a_b"]


def test_ad_guncellenince_yeni_adla_bulunur(client, kutuphaneci_token):
    kimlikler = _kitaplari_ekle(client, kutuphaneci_token)
    cevap = client.put(
        f"/kitaplar/{kimlikler['Kozmos']}",
        json={"baslik": "Soluk Mavi Nokta", "yazar": "Carl Sagan", "isbn": "isbn-4", "yayinYili": 1994, "kategori": "Bilim"},
        headers=_baslik(kutuphaneci_token),
    )
    assert cevap.status_code == 200
    assert _ara(client, q="soluk mavi") == ["Soluk Mavi Nokta"]
    assert _ara(client, q="kozmos") == []
