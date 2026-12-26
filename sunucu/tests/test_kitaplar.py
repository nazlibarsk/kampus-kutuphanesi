"""Kitap ve nüsha uç noktaları için testler (katalog, yetki, 404/409/422)."""

from datetime import datetime, timedelta

from app.orm_modeller import NushaDB, OduncDB

KITAP = {
    "baslik": "Suç ve Ceza",
    "yazar": "Dostoyevski",
    "isbn": "978-0001",
    "yayinYili": 1866,
    "kategori": "Roman",
}


def _baslik(token):
    return {"Authorization": f"Bearer {token}"}


def _kitap_ekle(client, token, **degisiklik):
    """Kütüphaneci olarak bir kitap ekler; istenen alanlar değiştirilebilir."""
    cevap = client.post("/kitaplar", json={**KITAP, **degisiklik}, headers=_baslik(token))
    assert cevap.status_code == 201
    return cevap.json()


def _nusha_ekle(client, token, kitap_id, barkod):
    cevap = client.post(
        f"/kitaplar/{kitap_id}/nushalar", json={"barkod": barkod}, headers=_baslik(token)
    )
    assert cevap.status_code == 201
    return cevap.json()


def _aktif_odunc_ekle(fabrika, nusha_id, kullanici_id, son_iade_tarihi):
    """Aktif ödünç kaydını ödünç uç noktasından geçmeden doğrudan veritabanına ekler
    (yalnız kitap/nüsha kuralı denensin; profil ve limit kuralları devreye girmesin)."""
    with fabrika() as db:
        db.get(NushaDB, nusha_id).durum = "oduncte"
        db.add(
            OduncDB(
                nusha_id=nusha_id,
                kullanici_id=kullanici_id,
                alis_tarihi=datetime.now().isoformat(),
                son_iade_tarihi=son_iade_tarihi,
                iade_tarihi=None,
                durum="aktif",
            )
        )
        db.commit()


# --- Katalog (herkese açık okuma) -------------------------------------------


def test_ziyaretci_katalogu_gorur_200(client, kutuphaneci_token):
    _kitap_ekle(client, kutuphaneci_token)
    cevap = client.get("/kitaplar")  # token YOK
    assert cevap.status_code == 200
    assert cevap.json()[0]["yayinYili"] == 1866


def test_kategori_filtresi(client, kutuphaneci_token):
    _kitap_ekle(client, kutuphaneci_token, isbn="1", kategori="Roman")
    _kitap_ekle(client, kutuphaneci_token, isbn="2", kategori="Bilim")
    cevap = client.get("/kitaplar", params={"kategori": "Bilim"})
    assert [k["isbn"] for k in cevap.json()] == ["2"]


def test_sayfalama_boyut_2(client, kutuphaneci_token):
    for isbn in ("1", "2", "3"):
        _kitap_ekle(client, kutuphaneci_token, isbn=isbn)
    sayfa1 = client.get("/kitaplar", params={"sayfa": 1, "boyut": 2}).json()
    sayfa2 = client.get("/kitaplar", params={"sayfa": 2, "boyut": 2}).json()
    assert len(sayfa1) == 2
    assert len(sayfa2) == 1  # boyut'tan kısa: son sayfa


def test_kategori_sayfa_ve_boyut_ayni_istekte(client, kutuphaneci_token):
    # Ödev Z1: filtre ve sayfalama birlikte. Romanlar 1, 3, 5; bilim kitapları araya girer.
    for isbn, kategori in (("1", "Roman"), ("2", "Bilim"), ("3", "Roman"),
                           ("4", "Bilim"), ("5", "Roman")):
        _kitap_ekle(client, kutuphaneci_token, isbn=isbn, kategori=kategori)
    sayfa1 = client.get("/kitaplar", params={"kategori": "Roman", "sayfa": 1, "boyut": 2})
    sayfa2 = client.get("/kitaplar", params={"kategori": "Roman", "sayfa": 2, "boyut": 2})
    sayfa3 = client.get("/kitaplar", params={"kategori": "Roman", "sayfa": 3, "boyut": 2})
    assert sayfa1.status_code == sayfa2.status_code == sayfa3.status_code == 200
    ilk_iki = [k["isbn"] for k in sayfa1.json()]
    son = [k["isbn"] for k in sayfa2.json()]
    assert len(ilk_iki) == 2 and len(son) == 1  # 3 roman: 2 + 1
    assert sorted(ilk_iki + son) == ["1", "3", "5"]  # yalnız romanlar, tekrar yok
    assert sayfa3.json() == []


def test_sayfalama_gecersiz_parametre_422(client):
    assert client.get("/kitaplar", params={"sayfa": 0}).status_code == 422
    assert client.get("/kitaplar", params={"boyut": 101}).status_code == 422


def test_kitap_detay_nushalar_ve_rafta_sayisi(client, kutuphaneci_token):
    kitap = _kitap_ekle(client, kutuphaneci_token)
    _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B1")
    nusha2 = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B2")
    client.patch(
        f"/nushalar/{nusha2['id']}", json={"durum": "kayip"}, headers=_baslik(kutuphaneci_token)
    )

    detay = client.get(f"/kitaplar/{kitap['id']}").json()
    assert len(detay["nushalar"]) == 2
    assert detay["raftaSayisi"] == 1


def test_katalog_listesinde_nusha_ve_rafta_sayisi(
    client, kutuphaneci_token, test_db_session_fabrikasi
):
    """Liste her kitapta toplam nüsha ve rafta sayısını döndürür (kayıp ve ödünçteki rafta sayılmaz)."""
    kitap = _kitap_ekle(client, kutuphaneci_token, isbn="1")
    _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B1")
    kayip = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B2")
    oduncte = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B3")
    client.patch(
        f"/nushalar/{kayip['id']}", json={"durum": "kayip"}, headers=_baslik(kutuphaneci_token)
    )
    son_iade = (datetime.now() + timedelta(days=14)).isoformat()
    _aktif_odunc_ekle(test_db_session_fabrikasi, oduncte["id"], 2, son_iade)
    _kitap_ekle(client, kutuphaneci_token, isbn="2")  # hiç nüshası yok

    liste = client.get("/kitaplar").json()
    assert [(k["isbn"], k["nushaSayisi"], k["raftaSayisi"]) for k in liste] == [
        ("1", 3, 1),
        ("2", 0, 0),
    ]


def test_nusha_sayilari_kategori_ve_sayfayla_dogru(client, kutuphaneci_token):
    """Sayım yalnız dönen sayfadaki kitaplara göre yapılır; filtre sayıları karıştırmaz."""
    roman = _kitap_ekle(client, kutuphaneci_token, isbn="1", kategori="Roman")
    bilim = _kitap_ekle(client, kutuphaneci_token, isbn="2", kategori="Bilim")
    _nusha_ekle(client, kutuphaneci_token, roman["id"], "R1")
    _nusha_ekle(client, kutuphaneci_token, bilim["id"], "S1")
    _nusha_ekle(client, kutuphaneci_token, bilim["id"], "S2")

    bilimler = client.get("/kitaplar", params={"kategori": "Bilim"}).json()
    assert [(k["isbn"], k["nushaSayisi"], k["raftaSayisi"]) for k in bilimler] == [("2", 2, 2)]
    sayfa2 = client.get("/kitaplar", params={"sayfa": 2, "boyut": 1}).json()
    assert [(k["isbn"], k["nushaSayisi"]) for k in sayfa2] == [("2", 2)]


def test_olmayan_kitap_404(client, kutuphaneci_token):
    baslik = _baslik(kutuphaneci_token)
    assert client.get("/kitaplar/999").status_code == 404
    assert client.put("/kitaplar/999", json=KITAP, headers=baslik).status_code == 404
    assert client.delete("/kitaplar/999", headers=baslik).status_code == 404


# --- Yetki (401 / 403) ------------------------------------------------------


def test_tokensiz_yazma_401(client):
    assert client.post("/kitaplar", json=KITAP).status_code == 401
    assert client.put("/kitaplar/1", json=KITAP).status_code == 401
    assert client.delete("/kitaplar/1").status_code == 401
    assert client.post("/kitaplar/1/nushalar", json={"barkod": "B1"}).status_code == 401
    assert client.get("/nushalar", params={"barkod": "B1"}).status_code == 401
    assert client.patch("/nushalar/1", json={"durum": "kayip"}).status_code == 401
    assert client.delete("/nushalar/1").status_code == 401


def test_gecersiz_token_401(client):
    cevap = client.post("/kitaplar", json=KITAP, headers=_baslik("gecersiz-bir-token"))
    assert cevap.status_code == 401


def test_uye_kitap_yonetemez_403(client, kutuphaneci_token, uye_token):
    kitap = _kitap_ekle(client, kutuphaneci_token)
    baslik = _baslik(uye_token)
    assert client.post("/kitaplar", json=KITAP, headers=baslik).status_code == 403
    assert client.put(f"/kitaplar/{kitap['id']}", json=KITAP, headers=baslik).status_code == 403
    assert client.delete(f"/kitaplar/{kitap['id']}", headers=baslik).status_code == 403
    nusha = client.post(f"/kitaplar/{kitap['id']}/nushalar", json={"barkod": "B1"}, headers=baslik)
    assert nusha.status_code == 403


def test_uye_nusha_islemleri_403(client, kutuphaneci_token, uye_token):
    kitap = _kitap_ekle(client, kutuphaneci_token)
    nusha = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B1")
    baslik = _baslik(uye_token)
    assert client.get("/nushalar", params={"barkod": "B1"}, headers=baslik).status_code == 403
    patch = client.patch(f"/nushalar/{nusha['id']}", json={"durum": "kayip"}, headers=baslik)
    assert patch.status_code == 403
    assert client.delete(f"/nushalar/{nusha['id']}", headers=baslik).status_code == 403


# --- Kitap ekleme / güncelleme / silme --------------------------------------


def test_kitap_ekle_201_ve_guncelle_200(client, kutuphaneci_token):
    kitap = _kitap_ekle(client, kutuphaneci_token)
    cevap = client.put(
        f"/kitaplar/{kitap['id']}",
        json={**KITAP, "baslik": "Suç ve Ceza (Yeni Baskı)"},
        headers=_baslik(kutuphaneci_token),
    )
    assert cevap.status_code == 200
    assert cevap.json()["baslik"] == "Suç ve Ceza (Yeni Baskı)"


def test_ayni_isbn_409(client, kutuphaneci_token):
    baslik = _baslik(kutuphaneci_token)
    _kitap_ekle(client, kutuphaneci_token, isbn="1")
    ikinci = _kitap_ekle(client, kutuphaneci_token, isbn="2")

    assert client.post("/kitaplar", json={**KITAP, "isbn": "1"}, headers=baslik).status_code == 409
    # Güncellemede de başka kitabın ISBN'i alınamaz.
    put = client.put(f"/kitaplar/{ikinci['id']}", json={**KITAP, "isbn": "1"}, headers=baslik)
    assert put.status_code == 409


def test_kitap_sil_204_nushalariyla_birlikte(client, kutuphaneci_token):
    baslik = _baslik(kutuphaneci_token)
    kitap = _kitap_ekle(client, kutuphaneci_token)
    _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B1")

    assert client.delete(f"/kitaplar/{kitap['id']}", headers=baslik).status_code == 204
    assert client.get(f"/kitaplar/{kitap['id']}").status_code == 404
    # cascade: nüsha da silindi
    assert client.get("/nushalar", params={"barkod": "B1"}, headers=baslik).status_code == 404


def test_aktif_odunclu_kitap_silinemez_409(
    client, kutuphaneci_token, _tohum_kullanicilar, test_db_session_fabrikasi
):
    _, uye1, _ = _tohum_kullanicilar
    kitap = _kitap_ekle(client, kutuphaneci_token)
    nusha = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B1")
    gelecek = (datetime.now() + timedelta(days=14)).isoformat()
    _aktif_odunc_ekle(test_db_session_fabrikasi, nusha["id"], uye1.id, gelecek)

    cevap = client.delete(f"/kitaplar/{kitap['id']}", headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 409
    assert client.get(f"/kitaplar/{kitap['id']}").status_code == 200  # silinmedi


def test_geciken_odunclu_kitap_silinemez_409(
    client, kutuphaneci_token, _tohum_kullanicilar, test_db_session_fabrikasi
):
    # Son iade tarihi geçmiş ama iade edilmemiş ödünç hâlâ "aktif"tir.
    _, uye1, _ = _tohum_kullanicilar
    kitap = _kitap_ekle(client, kutuphaneci_token)
    nusha = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B1")
    gecmis = (datetime.now() - timedelta(days=3)).isoformat()
    _aktif_odunc_ekle(test_db_session_fabrikasi, nusha["id"], uye1.id, gecmis)

    cevap = client.delete(f"/kitaplar/{kitap['id']}", headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 409


# --- Nüsha ------------------------------------------------------------------


def test_olmayan_kitaba_nusha_404(client, kutuphaneci_token):
    # FK hatası 409'a düşmemeli: kitap önce kontrol edilir.
    cevap = client.post(
        "/kitaplar/999/nushalar", json={"barkod": "B1"}, headers=_baslik(kutuphaneci_token)
    )
    assert cevap.status_code == 404


def test_ayni_barkod_409(client, kutuphaneci_token):
    kitap = _kitap_ekle(client, kutuphaneci_token)
    _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B1")
    cevap = client.post(
        f"/kitaplar/{kitap['id']}/nushalar", json={"barkod": "B1"},
        headers=_baslik(kutuphaneci_token),
    )
    assert cevap.status_code == 409


def test_barkodla_nusha_bul(client, kutuphaneci_token):
    baslik = _baslik(kutuphaneci_token)
    kitap = _kitap_ekle(client, kutuphaneci_token)
    nusha = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B1")

    bulunan = client.get("/nushalar", params={"barkod": "B1"}, headers=baslik)
    assert bulunan.status_code == 200
    assert bulunan.json()["id"] == nusha["id"]
    assert client.get("/nushalar", params={"barkod": "YOK"}, headers=baslik).status_code == 404


def test_nusha_kayip_yap_ve_sil(client, kutuphaneci_token):
    baslik = _baslik(kutuphaneci_token)
    kitap = _kitap_ekle(client, kutuphaneci_token)
    nusha = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B1")

    patch = client.patch(f"/nushalar/{nusha['id']}", json={"durum": "kayip"}, headers=baslik)
    assert patch.status_code == 200
    assert patch.json()["durum"] == "kayip"
    assert client.delete(f"/nushalar/{nusha['id']}", headers=baslik).status_code == 204


def test_olmayan_nusha_404(client, kutuphaneci_token):
    baslik = _baslik(kutuphaneci_token)
    assert client.patch("/nushalar/999", json={"durum": "kayip"}, headers=baslik).status_code == 404
    assert client.delete("/nushalar/999", headers=baslik).status_code == 404


def test_oduncteki_nusha_degistirilemez_ve_silinemez_409(
    client, kutuphaneci_token, _tohum_kullanicilar, test_db_session_fabrikasi
):
    _, uye1, _ = _tohum_kullanicilar
    baslik = _baslik(kutuphaneci_token)
    kitap = _kitap_ekle(client, kutuphaneci_token)
    nusha = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B1")
    gelecek = (datetime.now() + timedelta(days=14)).isoformat()
    _aktif_odunc_ekle(test_db_session_fabrikasi, nusha["id"], uye1.id, gelecek)

    patch = client.patch(f"/nushalar/{nusha['id']}", json={"durum": "kayip"}, headers=baslik)
    assert patch.status_code == 409
    assert client.delete(f"/nushalar/{nusha['id']}", headers=baslik).status_code == 409


# --- Barkod düzeltme (§1.1 "nüsha düzenler") --------------------------------


def test_barkod_duzeltilir_200(client, kutuphaneci_token):
    baslik = _baslik(kutuphaneci_token)
    kitap = _kitap_ekle(client, kutuphaneci_token)
    nusha = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B1")

    cevap = client.patch(f"/nushalar/{nusha['id']}", json={"barkod": "  b9  "}, headers=baslik)
    assert cevap.status_code == 200
    assert cevap.json()["barkod"] == "B9"  # boşluk silindi, küçük harf büyüdü
    assert cevap.json()["durum"] == "rafta"  # durum değişmedi
    assert client.get("/nushalar", params={"barkod": "B9"}, headers=baslik).json()["id"] == nusha["id"]
    assert client.get("/nushalar", params={"barkod": "B1"}, headers=baslik).status_code == 404
    # Aynı barkod yeniden gönderilirse bir şey değişmez
    assert client.patch(f"/nushalar/{nusha['id']}", json={"barkod": "B9"}, headers=baslik).status_code == 200


def test_baska_nushanin_barkodu_409(client, kutuphaneci_token):
    baslik = _baslik(kutuphaneci_token)
    kitap = _kitap_ekle(client, kutuphaneci_token)
    _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B1")
    ikinci = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B2")

    cevap = client.patch(f"/nushalar/{ikinci['id']}", json={"barkod": "B1"}, headers=baslik)
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == "Bu barkod zaten kayıtlı"
    # Küçük harfle yazılan da aynı barkod sayılır
    assert client.patch(f"/nushalar/{ikinci['id']}", json={"barkod": " b1"}, headers=baslik).status_code == 409
    assert client.get("/nushalar", params={"barkod": "B2"}, headers=baslik).json()["id"] == ikinci["id"]


def test_nusha_eklerken_barkod_temizlenir(client, kutuphaneci_token):
    baslik = _baslik(kutuphaneci_token)
    kitap = _kitap_ekle(client, kutuphaneci_token)
    nusha = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "  b5-1 ")
    assert nusha["barkod"] == "B5-1"
    # Aynı barkod büyük harfle ya da boşluklu yazılsa da 409
    for barkod in ("B5-1", "b5-1", " B5-1 "):
        cevap = client.post(f"/kitaplar/{kitap['id']}/nushalar", json={"barkod": barkod}, headers=baslik)
        assert cevap.status_code == 409, barkod
    # Yalnız boşluk 422
    cevap = client.post(f"/kitaplar/{kitap['id']}/nushalar", json={"barkod": "   "}, headers=baslik)
    assert cevap.status_code == 422
    # Barkodla arama da aynı kuralla (okuyucu küçük harf ya da boşluk gönderebilir)
    assert client.get("/nushalar", params={"barkod": " b5-1"}, headers=baslik).json()["id"] == nusha["id"]


def test_bos_barkod_ve_bos_govde_422(client, kutuphaneci_token):
    baslik = _baslik(kutuphaneci_token)
    kitap = _kitap_ekle(client, kutuphaneci_token)
    nusha = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B1")
    for govde in ({"barkod": ""}, {"barkod": "   "}, {}, {"barkod": None, "durum": None}):
        assert client.patch(f"/nushalar/{nusha['id']}", json=govde, headers=baslik).status_code == 422, govde


def test_oduncteki_nushanin_barkodu_duzeltilir_durumu_409(
    client, kutuphaneci_token, _tohum_kullanicilar, test_db_session_fabrikasi
):
    _, uye1, _ = _tohum_kullanicilar
    baslik = _baslik(kutuphaneci_token)
    kitap = _kitap_ekle(client, kutuphaneci_token)
    nusha = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B1")
    gelecek = (datetime.now() + timedelta(days=14)).isoformat()
    _aktif_odunc_ekle(test_db_session_fabrikasi, nusha["id"], uye1.id, gelecek)

    # Barkod düzelir; ödünç nüsha kimliğine bağlı, aynen kalır ve yeni barkodu gösterir
    cevap = client.patch(f"/nushalar/{nusha['id']}", json={"barkod": "B9"}, headers=baslik)
    assert cevap.status_code == 200
    assert cevap.json()["durum"] == "oduncte"
    aktifler = [o for o in client.get("/oduncler", headers=baslik).json() if o["durum"] == "aktif"]
    assert [(o["nushaId"], o["barkod"]) for o in aktifler] == [(nusha["id"], "B9")]

    # Durum değişikliği ödünçte yine 409; barkodla birlikte gelirse barkod da değişmez
    for govde in ({"durum": "kayip"}, {"durum": "rafta"}, {"durum": "kayip", "barkod": "B7"}):
        cevap = client.patch(f"/nushalar/{nusha['id']}", json=govde, headers=baslik)
        assert cevap.status_code == 409, govde
        assert cevap.json()["detail"] == "Nüsha ödünçte, önce iade alınmalı"
    assert client.get("/nushalar", params={"barkod": "B9"}, headers=baslik).json()["durum"] == "oduncte"


def test_barkod_duzeltme_yetkisi(client, kutuphaneci_token, uye_token):
    kitap = _kitap_ekle(client, kutuphaneci_token)
    nusha = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B1")
    assert client.patch(f"/nushalar/{nusha['id']}", json={"barkod": "B9"}).status_code == 401
    assert client.patch(f"/nushalar/{nusha['id']}", json={"barkod": "B9"},
                        headers=_baslik(uye_token)).status_code == 403


def test_patch_oduncte_gonderilince_422(client, kutuphaneci_token):
    # "oduncte"ye yalnız ödünç verme işlemi geçirir; elle gönderilemez.
    kitap = _kitap_ekle(client, kutuphaneci_token)
    nusha = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B1")
    cevap = client.patch(
        f"/nushalar/{nusha['id']}", json={"durum": "oduncte"}, headers=_baslik(kutuphaneci_token)
    )
    assert cevap.status_code == 422


# --- İsteğe bağlı özet alanı ---


def test_ozetle_kitap_ekle_201_detayda_doner(client, kutuphaneci_token):
    ozet = "Birinci paragraf.\n\nİkinci paragraf."
    kitap = _kitap_ekle(client, kutuphaneci_token, ozet=ozet)
    assert kitap["ozet"] == ozet
    detay = client.get(f"/kitaplar/{kitap['id']}")
    assert detay.status_code == 200
    assert detay.json()["ozet"] == ozet


def test_ozetsiz_kitap_ekle_201_ozet_none(client, kutuphaneci_token):
    kitap = _kitap_ekle(client, kutuphaneci_token)  # KITAP'ta ozet yok
    assert kitap["ozet"] is None
    assert client.get(f"/kitaplar/{kitap['id']}").json()["ozet"] is None


def test_ozet_guncelle_200(client, kutuphaneci_token):
    kitap = _kitap_ekle(client, kutuphaneci_token, ozet="Eski özet.")
    cevap = client.put(
        f"/kitaplar/{kitap['id']}",
        json={**KITAP, "ozet": "Yeni özet."},
        headers=_baslik(kutuphaneci_token),
    )
    assert cevap.status_code == 200
    assert cevap.json()["ozet"] == "Yeni özet."
    assert client.get(f"/kitaplar/{kitap['id']}").json()["ozet"] == "Yeni özet."


def test_ozet_2000_karakteri_asinca_422(client, kutuphaneci_token):
    baslik = _baslik(kutuphaneci_token)
    # Tam 2000 karakter kabul edilir, 2001 reddedilir (ekleme ve güncelleme).
    kitap = _kitap_ekle(client, kutuphaneci_token, ozet="a" * 2000)
    cevap = client.post("/kitaplar", json={**KITAP, "isbn": "978-0002", "ozet": "a" * 2001}, headers=baslik)
    assert cevap.status_code == 422
    put = client.put(f"/kitaplar/{kitap['id']}", json={**KITAP, "ozet": "a" * 2001}, headers=baslik)
    assert put.status_code == 422
