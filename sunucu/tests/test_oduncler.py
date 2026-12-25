"""Ödünç verme, iade ve listeler için testler (ödev Z3, Z4, Z5, Z7, Z8)."""

from datetime import datetime, timedelta

from app.orm_modeller import NushaDB, OduncDB

KITAP = {"baslik": "Kürk Mantolu Madonna", "yazar": "Sabahattin Ali",
         "yayinYili": 1943, "kategori": "Roman"}


def _baslik(token):
    return {"Authorization": f"Bearer {token}"}


def _nusha_hazirla(client, token, isbn="1", barkod="B1"):
    """Bir kitap ve onun bir nüshasını ekler; nüshayı döner."""
    kitap = client.post("/kitaplar", json={**KITAP, "isbn": isbn}, headers=_baslik(token)).json()
    nusha = client.post(
        f"/kitaplar/{kitap['id']}/nushalar", json={"barkod": barkod}, headers=_baslik(token)
    )
    return nusha.json()


def _odunc_ver(client, token, nusha_id, kullanici_id):
    return client.post(
        "/oduncler", json={"nushaId": nusha_id, "kullaniciId": kullanici_id},
        headers=_baslik(token),
    )


def _son_iade_tarihini_gecmise_cek(fabrika, odunc_id, gun):
    """Gecikmeyi beklemeden denemek için son iade tarihini veritabanında geçmişe alır."""
    with fabrika() as db:
        db.get(OduncDB, odunc_id).son_iade_tarihi = (
            datetime.now() - timedelta(days=gun)
        ).isoformat()
        db.commit()


# --- Yetki ------------------------------------------------------------------


def test_tokensiz_odunc_islemleri_401(client):
    assert client.post("/oduncler", json={"nushaId": 1, "kullaniciId": 1}).status_code == 401
    assert client.get("/oduncler").status_code == 401
    assert client.get("/oduncler/benim").status_code == 401
    assert client.post("/oduncler/1/iade").status_code == 401


def test_uye_odunc_veremez_403(client, uye_token, _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    assert _odunc_ver(client, uye_token, 1, uye1.id).status_code == 403


def test_uye_odunc_listesi_403(client, uye_token):
    assert client.get("/oduncler", headers=_baslik(uye_token)).status_code == 403
    gecikmis = client.get("/oduncler", params={"gecikmis": "true"}, headers=_baslik(uye_token))
    assert gecikmis.status_code == 403


def test_uye_iade_alamaz_403(client, kutuphaneci_token, uye_token, _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    nusha = _nusha_hazirla(client, kutuphaneci_token)
    odunc = _odunc_ver(client, kutuphaneci_token, nusha["id"], uye1.id).json()
    cevap = client.post(f"/oduncler/{odunc['id']}/iade", headers=_baslik(uye_token))
    assert cevap.status_code == 403


# --- Ödünç verme ------------------------------------------------------------


def test_odunc_ver_201_nusha_oduncte_14_gun(client, kutuphaneci_token, _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    nusha = _nusha_hazirla(client, kutuphaneci_token, barkod="B-777")

    cevap = _odunc_ver(client, kutuphaneci_token, nusha["id"], uye1.id)
    assert cevap.status_code == 201
    odunc = cevap.json()
    assert odunc["durum"] == "aktif"
    assert odunc["iadeTarihi"] is None
    # Ekran alanları ilişkilerden doğru doluyor:
    assert odunc["kitapBaslik"] == "Kürk Mantolu Madonna"
    assert odunc["barkod"] == "B-777"
    assert odunc["kullaniciAdi"] == "202600001"  # uye1'in okul numarası
    # 14 gün (Z3):
    alis = datetime.fromisoformat(odunc["alisTarihi"])
    son = datetime.fromisoformat(odunc["sonIadeTarihi"])
    assert son - alis == timedelta(days=14)
    # Nüsha artık ödünçte:
    barkodla = client.get("/nushalar", params={"barkod": "B-777"}, headers=_baslik(kutuphaneci_token))
    assert barkodla.json()["durum"] == "oduncte"


def test_odunc_cevabi_kitap_id_doner(client, kutuphaneci_token, uye_token, _tohum_kullanicilar):
    """Yalnız okunur kitapId nüshanın kitabından dolar; POST cevabında ve
    üyenin kendi listesinde (Hesabım) aynı kitabı gösterir."""
    _, uye1, _ = _tohum_kullanicilar
    kitap = client.post("/kitaplar", json={**KITAP, "isbn": "42"},
                        headers=_baslik(kutuphaneci_token)).json()
    nusha = client.post(f"/kitaplar/{kitap['id']}/nushalar", json={"barkod": "B-42"},
                        headers=_baslik(kutuphaneci_token)).json()

    odunc = _odunc_ver(client, kutuphaneci_token, nusha["id"], uye1.id).json()
    assert odunc["kitapId"] == kitap["id"]

    benim = client.get("/oduncler/benim", headers=_baslik(uye_token)).json()
    assert [o["kitapId"] for o in benim if o["id"] == odunc["id"]] == [kitap["id"]]


def test_olmayan_nusha_odunc_404(client, kutuphaneci_token, _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    cevap = _odunc_ver(client, kutuphaneci_token, 999, uye1.id)
    assert cevap.status_code == 404
    assert cevap.json()["detail"] == "Nüsha bulunamadı"


def test_olmayan_uye_odunc_404(client, kutuphaneci_token):
    nusha = _nusha_hazirla(client, kutuphaneci_token)
    cevap = _odunc_ver(client, kutuphaneci_token, nusha["id"], 999)
    assert cevap.status_code == 404
    assert cevap.json()["detail"] == "Üye bulunamadı"


def test_kutuphaneciye_odunc_422(client, kutuphaneci_token, _tohum_kullanicilar):
    kutuphaneci, _, _ = _tohum_kullanicilar
    nusha = _nusha_hazirla(client, kutuphaneci_token)
    assert _odunc_ver(client, kutuphaneci_token, nusha["id"], kutuphaneci.id).status_code == 422


def test_kayip_nusha_odunc_409(client, kutuphaneci_token, _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    nusha = _nusha_hazirla(client, kutuphaneci_token)
    client.patch(f"/nushalar/{nusha['id']}", json={"durum": "kayip"},
                 headers=_baslik(kutuphaneci_token))
    cevap = _odunc_ver(client, kutuphaneci_token, nusha["id"], uye1.id)
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == "Nüsha rafta değil"


def test_ayni_nusha_iki_kez_409(client, kutuphaneci_token, _tohum_kullanicilar):
    _, uye1, uye2 = _tohum_kullanicilar
    nusha = _nusha_hazirla(client, kutuphaneci_token)
    assert _odunc_ver(client, kutuphaneci_token, nusha["id"], uye1.id).status_code == 201
    assert _odunc_ver(client, kutuphaneci_token, nusha["id"], uye2.id).status_code == 409


def test_kismi_indeks_son_guvence_409(
    client, kutuphaneci_token, _tohum_kullanicilar, test_db_session_fabrikasi
):
    """Uygulama kontrolü atlatılsa bile (nüsha elle 'rafta' yapıldı) veritabanındaki
    kısmi UNIQUE indeks ikinci aktif ödüncü reddeder; 500 değil 409 döner."""
    _, uye1, uye2 = _tohum_kullanicilar
    nusha = _nusha_hazirla(client, kutuphaneci_token)
    assert _odunc_ver(client, kutuphaneci_token, nusha["id"], uye1.id).status_code == 201
    with test_db_session_fabrikasi() as db:
        db.get(NushaDB, nusha["id"]).durum = "rafta"  # tutarsızlık yarat
        db.commit()

    cevap = _odunc_ver(client, kutuphaneci_token, nusha["id"], uye2.id)
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == "Nüsha zaten ödünçte"


def test_dorduncu_odunc_409(client, kutuphaneci_token, _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    odunc_idleri = []
    for i in range(1, 4):
        nusha = _nusha_hazirla(client, kutuphaneci_token, isbn=str(i), barkod=f"B{i}")
        cevap = _odunc_ver(client, kutuphaneci_token, nusha["id"], uye1.id)
        assert cevap.status_code == 201
        odunc_idleri.append(cevap.json()["id"])
    dorduncu = _nusha_hazirla(client, kutuphaneci_token, isbn="4", barkod="B4")
    cevap = _odunc_ver(client, kutuphaneci_token, dorduncu["id"], uye1.id)
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == "Ödünç limiti dolu"

    # Bir kitap iade edilince aktif sayısı 2'ye düşer; dördüncü kitap artık verilebilir.
    iade = client.post(f"/oduncler/{odunc_idleri[0]}/iade", headers=_baslik(kutuphaneci_token))
    assert iade.status_code == 200
    assert _odunc_ver(client, kutuphaneci_token, dorduncu["id"], uye1.id).status_code == 201


def test_gecikmis_uye_yeni_odunc_alabilir_201(
    client, kutuphaneci_token, _tohum_kullanicilar, test_db_session_fabrikasi
):
    # Karar: ödevde yalnız 3 sınırı var; gecikmiş ödünç tek başına engel değil.
    _, uye1, _ = _tohum_kullanicilar
    ilk = _nusha_hazirla(client, kutuphaneci_token, isbn="1", barkod="B1")
    odunc = _odunc_ver(client, kutuphaneci_token, ilk["id"], uye1.id).json()
    _son_iade_tarihini_gecmise_cek(test_db_session_fabrikasi, odunc["id"], gun=1)

    ikinci = _nusha_hazirla(client, kutuphaneci_token, isbn="2", barkod="B2")
    assert _odunc_ver(client, kutuphaneci_token, ikinci["id"], uye1.id).status_code == 201


# --- İade -------------------------------------------------------------------


def test_iade_sonrasi_nusha_rafta_kayit_silinmez(client, kutuphaneci_token, uye_token,
                                                 _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    nusha = _nusha_hazirla(client, kutuphaneci_token, barkod="B1")
    odunc = _odunc_ver(client, kutuphaneci_token, nusha["id"], uye1.id).json()

    cevap = client.post(f"/oduncler/{odunc['id']}/iade", headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 200
    assert cevap.json()["durum"] == "iade_edildi"
    assert cevap.json()["iadeTarihi"] is not None
    # Nüsha rafa döndü (Z4):
    barkodla = client.get("/nushalar", params={"barkod": "B1"}, headers=_baslik(kutuphaneci_token))
    assert barkodla.json()["durum"] == "rafta"
    # Kayıt silinmedi, üyenin geçmişinde duruyor:
    benim = client.get("/oduncler/benim", headers=_baslik(uye_token)).json()
    assert [o["id"] for o in benim] == [odunc["id"]]


def test_iade_sonrasi_tekrar_odunc_201(client, kutuphaneci_token, _tohum_kullanicilar):
    # Kısmi indeks yalnız aktif kayıtlara bakar; iade edilmiş eski kayıt engel değil.
    _, uye1, uye2 = _tohum_kullanicilar
    nusha = _nusha_hazirla(client, kutuphaneci_token)
    odunc = _odunc_ver(client, kutuphaneci_token, nusha["id"], uye1.id).json()
    client.post(f"/oduncler/{odunc['id']}/iade", headers=_baslik(kutuphaneci_token))
    assert _odunc_ver(client, kutuphaneci_token, nusha["id"], uye2.id).status_code == 201


def test_olmayan_odunc_iade_404(client, kutuphaneci_token):
    cevap = client.post("/oduncler/999/iade", headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 404


def test_iade_edilmis_tekrar_iade_409(client, kutuphaneci_token, _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    nusha = _nusha_hazirla(client, kutuphaneci_token)
    odunc = _odunc_ver(client, kutuphaneci_token, nusha["id"], uye1.id).json()
    baslik = _baslik(kutuphaneci_token)
    assert client.post(f"/oduncler/{odunc['id']}/iade", headers=baslik).status_code == 200
    ikinci = client.post(f"/oduncler/{odunc['id']}/iade", headers=baslik)
    assert ikinci.status_code == 409
    assert ikinci.json()["detail"] == "Bu ödünç zaten iade edilmiş"


# --- Listeler ---------------------------------------------------------------


def test_benim_yalniz_kendi_oduncleri(client, kutuphaneci_token, uye_token, _tohum_kullanicilar):
    _, uye1, uye2 = _tohum_kullanicilar
    n1 = _nusha_hazirla(client, kutuphaneci_token, isbn="1", barkod="B1")
    n2 = _nusha_hazirla(client, kutuphaneci_token, isbn="2", barkod="B2")
    _odunc_ver(client, kutuphaneci_token, n1["id"], uye1.id)
    _odunc_ver(client, kutuphaneci_token, n2["id"], uye2.id)

    benim = client.get("/oduncler/benim", headers=_baslik(uye_token))
    assert benim.status_code == 200  # 422 değil: /benim, /{odunc_id}'den önce tanımlı
    assert {o["kullaniciAdi"] for o in benim.json()} == {"202600001"}  # yalnız uye1'inkiler
    # Karar: kütüphaneci de çağırabilir, kendi (boş) listesini görür.
    kutuphaneci = client.get("/oduncler/benim", headers=_baslik(kutuphaneci_token))
    assert kutuphaneci.status_code == 200
    assert kutuphaneci.json() == []


def test_gecikmis_liste(client, kutuphaneci_token, _tohum_kullanicilar, test_db_session_fabrikasi):
    _, uye1, uye2 = _tohum_kullanicilar
    baslik = _baslik(kutuphaneci_token)
    n1 = _nusha_hazirla(client, kutuphaneci_token, isbn="1", barkod="GEC")
    n2 = _nusha_hazirla(client, kutuphaneci_token, isbn="2", barkod="ZAMANINDA")
    n3 = _nusha_hazirla(client, kutuphaneci_token, isbn="3", barkod="GEC-IADE")
    gecikecek = _odunc_ver(client, kutuphaneci_token, n1["id"], uye1.id).json()
    _odunc_ver(client, kutuphaneci_token, n2["id"], uye2.id)
    gec_iade = _odunc_ver(client, kutuphaneci_token, n3["id"], uye2.id).json()
    _son_iade_tarihini_gecmise_cek(test_db_session_fabrikasi, gecikecek["id"], gun=3)
    # Süresi geçmiş ama İADE EDİLMİŞ ödünç gecikmiş sayılmaz:
    _son_iade_tarihini_gecmise_cek(test_db_session_fabrikasi, gec_iade["id"], gun=5)
    assert client.post(f"/oduncler/{gec_iade['id']}/iade", headers=baslik).status_code == 200

    cevap = client.get("/oduncler", params={"gecikmis": "true"}, headers=baslik)
    assert cevap.status_code == 200
    assert [o["barkod"] for o in cevap.json()] == ["GEC"]


def test_tum_liste_iade_edilenler_dahil_en_yeni_ustte(client, kutuphaneci_token,
                                                      _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    baslik = _baslik(kutuphaneci_token)
    n1 = _nusha_hazirla(client, kutuphaneci_token, isbn="1", barkod="B1")
    n2 = _nusha_hazirla(client, kutuphaneci_token, isbn="2", barkod="B2")
    eski = _odunc_ver(client, kutuphaneci_token, n1["id"], uye1.id).json()
    client.post(f"/oduncler/{eski['id']}/iade", headers=baslik)
    yeni = _odunc_ver(client, kutuphaneci_token, n2["id"], uye1.id).json()

    liste = client.get("/oduncler", headers=baslik).json()
    assert [o["id"] for o in liste] == [yeni["id"], eski["id"]]
    assert liste[1]["durum"] == "iade_edildi"


# --- E5 süre uzatma ---------------------------------------------------------


def _uzat(client, token, odunc_id):
    return client.post(f"/oduncler/{odunc_id}/uzat", headers=_baslik(token) if token else {})


def _uye1e_odunc(client, kutuphaneci_token, uye1, barkod="U1"):
    """Tek nüshalı bir kitap ekleyip uye1'e ödünç verir; ödüncü döner."""
    nusha = _nusha_hazirla(client, kutuphaneci_token, isbn=barkod, barkod=barkod)
    return _odunc_ver(client, kutuphaneci_token, nusha["id"], uye1.id).json()


def test_uzat_200_son_iade_7_gun_ileri(client, kutuphaneci_token, uye_token, _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    odunc = _uye1e_odunc(client, kutuphaneci_token, uye1)
    assert odunc["uzatildi"] is False

    cevap = _uzat(client, uye_token, odunc["id"])
    assert cevap.status_code == 200
    uzatilmis = cevap.json()
    assert uzatilmis["uzatildi"] is True
    # 7 gün bugünden değil, eski son iade tarihinden sayılır:
    eski = datetime.fromisoformat(odunc["sonIadeTarihi"])
    yeni = datetime.fromisoformat(uzatilmis["sonIadeTarihi"])
    assert yeni - eski == timedelta(days=7)
    # Kalıcı: üyenin kendi listesinde de yeni tarih görünür.
    benim = client.get("/oduncler/benim", headers=_baslik(uye_token)).json()
    assert benim[0]["sonIadeTarihi"] == uzatilmis["sonIadeTarihi"]


def test_ikinci_uzatma_409(client, kutuphaneci_token, uye_token, _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    odunc = _uye1e_odunc(client, kutuphaneci_token, uye1)
    assert _uzat(client, uye_token, odunc["id"]).status_code == 200

    cevap = _uzat(client, uye_token, odunc["id"])
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == "Bu ödünç zaten bir kez uzatıldı"


def test_bekleyen_rezervasyon_varken_uzatma_409(
    client, kutuphaneci_token, uye_token, uye2_token, _tohum_kullanicilar
):
    _, uye1, _ = _tohum_kullanicilar
    odunc = _uye1e_odunc(client, kutuphaneci_token, uye1)
    kitap_id = client.get("/oduncler/benim", headers=_baslik(uye_token)).json()[0]["kitapId"]
    # Tek nüsha ödünçte → rafta yok → uye2 sıraya girebilir.
    rez = client.post("/rezervasyonlar", json={"kitapId": kitap_id}, headers=_baslik(uye2_token))
    assert rez.status_code == 201

    cevap = _uzat(client, uye_token, odunc["id"])
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == "Bu kitabı bekleyen var, süre uzatılamaz"
    # Uzatılmadı: tarih ve bayrak aynı kaldı.
    benim = client.get("/oduncler/benim", headers=_baslik(uye_token)).json()[0]
    assert benim["uzatildi"] is False
    assert benim["sonIadeTarihi"] == odunc["sonIadeTarihi"]


def test_gecikmis_odunc_uzatilamaz_409(
    client, kutuphaneci_token, uye_token, _tohum_kullanicilar, test_db_session_fabrikasi
):
    _, uye1, _ = _tohum_kullanicilar
    odunc = _uye1e_odunc(client, kutuphaneci_token, uye1)
    _son_iade_tarihini_gecmise_cek(test_db_session_fabrikasi, odunc["id"], gun=2)

    cevap = _uzat(client, uye_token, odunc["id"])
    assert cevap.status_code == 409
    assert "Süresi geçmiş" in cevap.json()["detail"]


def test_iade_edilmis_odunc_uzatma_409(client, kutuphaneci_token, uye_token, _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    odunc = _uye1e_odunc(client, kutuphaneci_token, uye1)
    client.post(f"/oduncler/{odunc['id']}/iade", headers=_baslik(kutuphaneci_token))

    cevap = _uzat(client, uye_token, odunc["id"])
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == "İade edilmiş ödünç uzatılamaz"


def test_baskasinin_oduncunu_uzatma_403(
    client, kutuphaneci_token, uye2_token, _tohum_kullanicilar
):
    """Sahiplik: uye1'in ödüncünü ne uye2 ne de kütüphaneci uzatabilir."""
    _, uye1, _ = _tohum_kullanicilar
    odunc = _uye1e_odunc(client, kutuphaneci_token, uye1)

    assert _uzat(client, uye2_token, odunc["id"]).status_code == 403
    assert _uzat(client, kutuphaneci_token, odunc["id"]).status_code == 403


def test_tokensiz_uzatma_401(client):
    assert _uzat(client, None, 1).status_code == 401


def test_olmayan_odunc_uzatma_404(client, uye_token):
    cevap = _uzat(client, uye_token, 999)
    assert cevap.status_code == 404
    assert cevap.json()["detail"] == "Ödünç bulunamadı"
