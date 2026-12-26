"""Hazır rezervasyon testleri: nüsha rafa dönünce sıradaki ilk kişiye ayrılır.

İade, yeni nüsha ve kayıp nüshanın rafa konması nüshayı ayırır; ayrılan nüsha yalnız sahibine
ödünç verilir; hazır iptal edilir ya da nüsha kaybolursa sıra ilerler / geri döner.
Geçmiş kaydı (ödünç ya da rezervasyon) olan nüsha ve kitap silinmez (Z4).
"""

import pytest
from sqlalchemy.exc import IntegrityError

from app.orm_modeller import RezervasyonDB
from tests.test_rezervasyonlar import (
    _baslik,
    _iade_al,
    _kitap_ekle,
    _nusha_ekle,
    _odunc_ver,
    _oduncteki_kitap,
    _rezervasyon_durumu,
    _rezerve_et,
    _ucuncu_uye,
)


def _benim_rezervasyonum(client, token, rez_id):
    benim = client.get("/rezervasyonlar/benim", headers=_baslik(token)).json()
    return next(r for r in benim if r["id"] == rez_id)


def _sirali_kitap(client, kt, uye_token, uye2_token):
    """Tek nüshası uye3'te olan kitap; uye1 önce, uye2 sonra sıraya girer (iade yok).
    (kitap, nusha, odunc, rez1, rez2) döner."""
    uye3_id = _ucuncu_uye(client)
    kitap, nusha, odunc = _oduncteki_kitap(client, kt, uye3_id)
    rez1 = _rezerve_et(client, uye_token, kitap["id"]).json()
    rez2 = _rezerve_et(client, uye2_token, kitap["id"]).json()
    return kitap, nusha, odunc, rez1, rez2


# --- İade -------------------------------------------------------------------


def test_iade_ilk_sirayi_hazir_yapar_ikinci_bekler(client, kutuphaneci_token, uye_token,
                                                   uye2_token):
    _, nusha, odunc, rez1, rez2 = _sirali_kitap(client, kutuphaneci_token, uye_token, uye2_token)

    cevap = _iade_al(client, kutuphaneci_token, odunc["id"])
    assert cevap.status_code == 200
    assert cevap.json()["ayrilanOgrenciNo"] == "260001"
    assert cevap.json()["durum"] == "iade_edildi"

    rez = _benim_rezervasyonum(client, uye_token, rez1["id"])
    assert rez["durum"] == "hazir"
    assert rez["barkod"] == nusha["barkod"]
    assert _rezervasyon_durumu(client, uye2_token, rez2["id"]) == "bekliyor"


def test_hazir_varken_ikinci_rezervasyon_409(client, kutuphaneci_token, uye_token, uye2_token):
    # Ödev Z6: aynı kitapta ikinci aktif rezervasyon olmaz; hazır da aktif sayılır.
    kitap, _, odunc, rez1, _ = _sirali_kitap(client, kutuphaneci_token, uye_token, uye2_token)
    _iade_al(client, kutuphaneci_token, odunc["id"])
    assert _rezervasyon_durumu(client, uye_token, rez1["id"]) == "hazir"

    ikinci = _rezerve_et(client, uye_token, kitap["id"])
    assert ikinci.status_code == 409
    assert ikinci.json()["detail"] == "Zaten sıradasın"
    # Yeni kayıt açılmadı: üyenin bu kitaptaki tek rezervasyonu hâlâ hazır olanı.
    benim = client.get("/rezervasyonlar/benim", headers=_baslik(uye_token)).json()
    assert [r["id"] for r in benim if r["kitapId"] == kitap["id"]] == [rez1["id"]]


def test_bekleyen_yoksa_iade_kimseye_ayirmaz(client, kutuphaneci_token, _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    _, nusha, odunc = _oduncteki_kitap(client, kutuphaneci_token, uye1.id)
    cevap = _iade_al(client, kutuphaneci_token, odunc["id"])
    assert cevap.json()["ayrilanOgrenciNo"] is None


def test_bekleyen_rezervasyonda_barkod_yok(client, kutuphaneci_token, uye_token, uye2_token):
    _, _, _, rez1, _ = _sirali_kitap(client, kutuphaneci_token, uye_token, uye2_token)
    assert _benim_rezervasyonum(client, uye_token, rez1["id"])["barkod"] is None


# --- Ayrılan nüshayı ödünç verme --------------------------------------------


def test_ayrilan_nusha_baskasina_verilemez_409(client, kutuphaneci_token, uye_token, uye2_token,
                                               _tohum_kullanicilar):
    _, _, uye2 = _tohum_kullanicilar
    _, nusha, odunc, rez1, _ = _sirali_kitap(client, kutuphaneci_token, uye_token, uye2_token)
    _iade_al(client, kutuphaneci_token, odunc["id"])

    cevap = _odunc_ver(client, kutuphaneci_token, nusha["id"], uye2.id)
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == "Bu nüsha sırada bekleyen 260001 için ayrıldı"
    assert _rezervasyon_durumu(client, uye_token, rez1["id"]) == "hazir"  # değişmedi


def test_ayrilan_nushayi_sahibi_alinca_tamamlandi(client, kutuphaneci_token, uye_token,
                                                  uye2_token, _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    _, nusha, odunc, rez1, rez2 = _sirali_kitap(client, kutuphaneci_token, uye_token, uye2_token)
    _iade_al(client, kutuphaneci_token, odunc["id"])

    assert _odunc_ver(client, kutuphaneci_token, nusha["id"], uye1.id).status_code == 201
    assert _rezervasyon_durumu(client, uye_token, rez1["id"]) == "tamamlandi"
    assert _rezervasyon_durumu(client, uye2_token, rez2["id"]) == "bekliyor"


def test_sahibi_baska_nusha_alirsa_ayrilan_bosalir(client, kutuphaneci_token, uye_token,
                                                  uye2_token, _tohum_kullanicilar):
    """uye1'e B1 ayrılmış, bekleyen başka kimse yok; uye1 boştaki B2'yi alırsa B1 boşalır."""
    _, uye1, _ = _tohum_kullanicilar
    uye3_id = _ucuncu_uye(client)
    kitap, b1, odunc = _oduncteki_kitap(client, kutuphaneci_token, uye3_id)
    rez1 = _rezerve_et(client, uye_token, kitap["id"]).json()
    _iade_al(client, kutuphaneci_token, odunc["id"])  # B1 → uye1
    b2 = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B2")
    assert b2["ayrilanOgrenciNo"] is None  # bekleyen yok, B2 boş

    # uye2 sıraya giremez (B2 boş rafta); uye1 B2'yi alır → B1 serbest kalır.
    assert _odunc_ver(client, kutuphaneci_token, b2["id"], uye1.id).status_code == 201
    assert _rezervasyon_durumu(client, uye_token, rez1["id"]) == "tamamlandi"
    detay = client.get(f"/kitaplar/{kitap['id']}").json()
    assert detay["raftaSayisi"] == 1  # B1 artık boş
    # Şimdi B1 serbest olduğu için uye2 rezervasyon yapamaz; uye2 doğrudan alabilir.
    assert _rezerve_et(client, uye2_token, kitap["id"]).status_code == 409


def test_sahibi_baska_nusha_alirsa_ayrilan_sirada_bekleyene_gecer(
    client, kutuphaneci_token, uye_token, uye2_token, _tohum_kullanicilar, test_db_session_fabrikasi
):
    """uye1'e B1 ayrılmış, uye2 bekliyor, B2 de rafta ve boş (ör. ayırma sonrası eklenmiş ve
    serbest kalmış). uye1 B2'yi alırsa B1 uye2'ye geçer."""
    _, uye1, uye2 = _tohum_kullanicilar
    uye3_id = _ucuncu_uye(client)
    kitap, b1, odunc = _oduncteki_kitap(client, kutuphaneci_token, uye3_id)
    rez1 = _rezerve_et(client, uye_token, kitap["id"]).json()
    _iade_al(client, kutuphaneci_token, odunc["id"])  # B1 → uye1
    b2 = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B2")  # boş (bekleyen yok)
    # uye2'yi doğrudan sıraya koy (arayüzden giremez çünkü B2 boş; durum elle kurulur).
    with test_db_session_fabrikasi() as db:
        db.add(RezervasyonDB(kitap_id=kitap["id"], kullanici_id=uye2.id,
                             olusturma_zamani="2026-01-01T00:00:00", durum="bekliyor"))
        db.commit()

    assert _odunc_ver(client, kutuphaneci_token, b2["id"], uye1.id).status_code == 201
    assert _rezervasyon_durumu(client, uye_token, rez1["id"]) == "tamamlandi"
    rez2 = client.get("/rezervasyonlar/benim", headers=_baslik(uye2_token)).json()[0]
    assert rez2["durum"] == "hazir"
    assert rez2["barkod"] == b1["barkod"]


# --- Hazır iptali -----------------------------------------------------------


def test_hazir_iptal_edilince_siradakine_gecer(client, kutuphaneci_token, uye_token, uye2_token):
    _, nusha, odunc, rez1, rez2 = _sirali_kitap(client, kutuphaneci_token, uye_token, uye2_token)
    _iade_al(client, kutuphaneci_token, odunc["id"])

    assert client.delete(f"/rezervasyonlar/{rez1['id']}",
                         headers=_baslik(uye_token)).status_code == 204
    assert _rezervasyon_durumu(client, uye_token, rez1["id"]) == "iptal"
    rez = _benim_rezervasyonum(client, uye2_token, rez2["id"])
    assert rez["durum"] == "hazir"
    assert rez["barkod"] == nusha["barkod"]


def test_bekleyen_yokken_hazir_iptal_nushayi_bosaltir(client, kutuphaneci_token, uye_token,
                                                      _tohum_kullanicilar):
    _, _, uye2 = _tohum_kullanicilar
    kitap, nusha, odunc = _oduncteki_kitap(client, kutuphaneci_token, uye2.id)
    rez = _rezerve_et(client, uye_token, kitap["id"]).json()
    _iade_al(client, kutuphaneci_token, odunc["id"])
    client.delete(f"/rezervasyonlar/{rez['id']}", headers=_baslik(uye_token))

    detay = client.get(f"/kitaplar/{kitap['id']}").json()
    assert detay["raftaSayisi"] == 1
    assert detay["nushalar"][0]["ayrildi"] is False


# --- Yeni nüsha ve rafa dönen nüsha -----------------------------------------


def test_yeni_nusha_siradakine_ayrilir(client, kutuphaneci_token, uye_token):
    kitap = _kitap_ekle(client, kutuphaneci_token)  # nüshasız
    rez = _rezerve_et(client, uye_token, kitap["id"]).json()

    cevap = client.post(f"/kitaplar/{kitap['id']}/nushalar", json={"barkod": "Y1"},
                        headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 201
    assert cevap.json()["ayrilanOgrenciNo"] == "260001"
    assert cevap.json()["ayrildi"] is True
    assert _benim_rezervasyonum(client, uye_token, rez["id"])["barkod"] == "Y1"


def test_bekleyen_yokken_yeni_nusha_ayrilmaz(client, kutuphaneci_token):
    kitap = _kitap_ekle(client, kutuphaneci_token)
    cevap = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "Y1")
    assert cevap["ayrilanOgrenciNo"] is None
    assert cevap["ayrildi"] is False


def test_kayip_nusha_rafa_konunca_siradakine_ayrilir(client, kutuphaneci_token, uye_token):
    kitap = _kitap_ekle(client, kutuphaneci_token)
    nusha = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "K1")
    client.patch(f"/nushalar/{nusha['id']}", json={"durum": "kayip"},
                 headers=_baslik(kutuphaneci_token))
    rez = _rezerve_et(client, uye_token, kitap["id"]).json()  # rafta nüsha yok

    cevap = client.patch(f"/nushalar/{nusha['id']}", json={"durum": "rafta"},
                         headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 200
    assert cevap.json()["ayrilanOgrenciNo"] == "260001"
    assert _rezervasyon_durumu(client, uye_token, rez["id"]) == "hazir"


# --- Ayrılan nüsha kaybolur ya da silinir -----------------------------------


def test_ayrilan_nusha_kayip_olunca_rezervasyon_bekliyora_doner(client, kutuphaneci_token,
                                                                uye_token, uye2_token):
    _, nusha, odunc, rez1, rez2 = _sirali_kitap(client, kutuphaneci_token, uye_token, uye2_token)
    _iade_al(client, kutuphaneci_token, odunc["id"])

    cevap = client.patch(f"/nushalar/{nusha['id']}", json={"durum": "kayip"},
                         headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 200
    assert cevap.json()["ayrildi"] is False
    rez = _benim_rezervasyonum(client, uye_token, rez1["id"])
    assert rez["durum"] == "bekliyor" and rez["barkod"] is None
    assert _rezervasyon_durumu(client, uye2_token, rez2["id"]) == "bekliyor"

    # Yeni nüsha gelince sıra yeri korunmuş: yine önce uye1'e ayrılır.
    yeni = _nusha_ekle(client, kutuphaneci_token, nusha["kitapId"], "B9")
    assert yeni["ayrilanOgrenciNo"] == "260001"


def test_ayrilan_nusha_kayip_olunca_bos_nushaya_gecer(client, kutuphaneci_token, uye_token,
                                                     uye2_token):
    kitap, nusha, odunc, rez1, rez2 = _sirali_kitap(client, kutuphaneci_token, uye_token,
                                                    uye2_token)
    _iade_al(client, kutuphaneci_token, odunc["id"])  # B1 → uye1
    b2 = _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B2")  # B2 → uye2
    assert b2["ayrilanOgrenciNo"] == "260002"
    client.delete(f"/rezervasyonlar/{rez2['id']}", headers=_baslik(uye2_token))  # B2 boşalır

    cevap = client.patch(f"/nushalar/{nusha['id']}", json={"durum": "kayip"},
                         headers=_baslik(kutuphaneci_token))
    # uye1'in rezervasyonu boştaki B2'ye geçer; cevap kütüphaneciye kimin, hangi nüsha olduğunu söyler.
    assert cevap.json()["ayrilanOgrenciNo"] == "260001"
    assert cevap.json()["ayrilanBarkod"] == "B2"
    assert cevap.json()["barkod"] == nusha["barkod"]  # kaybolan nüsha
    rez = _benim_rezervasyonum(client, uye_token, rez1["id"])
    assert rez["durum"] == "hazir" and rez["barkod"] == "B2"


def test_ayrilan_nusha_kayip_baska_nusha_yoksa_ayrilan_bos(client, kutuphaneci_token, uye_token,
                                                           uye2_token):
    _, nusha, odunc, _, _ = _sirali_kitap(client, kutuphaneci_token, uye_token, uye2_token)
    _iade_al(client, kutuphaneci_token, odunc["id"])
    cevap = client.patch(f"/nushalar/{nusha['id']}", json={"durum": "kayip"},
                         headers=_baslik(kutuphaneci_token))
    assert cevap.json()["ayrilanOgrenciNo"] is None
    assert cevap.json()["ayrilanBarkod"] is None


def test_ayrilan_nushanin_barkodu_duzeltilir(client, kutuphaneci_token, uye_token, uye2_token):
    # Rezervasyon nüsha kimliğine bağlı: ayırma aynen kalır, öğrenci Hesabım'da yeni barkodu görür.
    _, nusha, odunc, rez1, _ = _sirali_kitap(client, kutuphaneci_token, uye_token, uye2_token)
    _iade_al(client, kutuphaneci_token, odunc["id"])
    cevap = client.patch(f"/nushalar/{nusha['id']}", json={"barkod": "b9"},
                         headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 200
    assert cevap.json()["barkod"] == "B9"
    assert cevap.json()["ayrildi"] is True
    rez = _benim_rezervasyonum(client, uye_token, rez1["id"])
    assert rez["durum"] == "hazir"
    assert rez["barkod"] == "B9"


# --- Silme: geçmiş kaydı olan nüsha ve kitap silinmez (Z4) ------------------


NUSHA_SILINEMEZ = "Bu nüshanın geçmiş kaydı var, silinemez. Kayıp olarak işaretleyebilirsin"
KITAP_SILINEMEZ = "Bu kitabın geçmiş kaydı var, silinemez"


def test_ayrilan_nusha_silinemez_409(client, kutuphaneci_token, uye_token, uye2_token):
    _, nusha, odunc, rez1, _ = _sirali_kitap(client, kutuphaneci_token, uye_token, uye2_token)
    _iade_al(client, kutuphaneci_token, odunc["id"])

    cevap = client.delete(f"/nushalar/{nusha['id']}", headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == NUSHA_SILINEMEZ
    rez = _benim_rezervasyonum(client, uye_token, rez1["id"])
    assert rez["durum"] == "hazir" and rez["barkod"] == nusha["barkod"]  # değişmedi


def test_odunc_gecmisi_olan_nusha_silinemez_409(client, kutuphaneci_token, uye_token,
                                                _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    _, nusha, odunc = _oduncteki_kitap(client, kutuphaneci_token, uye1.id)
    _iade_al(client, kutuphaneci_token, odunc["id"])  # nüsha rafta, eski ödünç kaydı var

    cevap = client.delete(f"/nushalar/{nusha['id']}", headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == NUSHA_SILINEMEZ
    # Ödünç geçmişi duruyor; nüsha kayıp olarak işaretlenebilir.
    benim = client.get("/oduncler/benim", headers=_baslik(uye_token)).json()
    assert [o["id"] for o in benim] == [odunc["id"]]
    kayip = client.patch(f"/nushalar/{nusha['id']}", json={"durum": "kayip"},
                         headers=_baslik(kutuphaneci_token))
    assert kayip.status_code == 200


def test_odunc_gecmisi_olan_kitap_silinemez_409(client, kutuphaneci_token, _tohum_kullanicilar):
    _, uye1, _ = _tohum_kullanicilar
    kitap, _, odunc = _oduncteki_kitap(client, kutuphaneci_token, uye1.id)
    _iade_al(client, kutuphaneci_token, odunc["id"])

    cevap = client.delete(f"/kitaplar/{kitap['id']}", headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == KITAP_SILINEMEZ
    assert client.get(f"/kitaplar/{kitap['id']}").status_code == 200


def test_rezervasyonlu_kitap_silinemez_409(client, kutuphaneci_token, uye_token, uye2_token):
    kitap, _, odunc, _, _ = _sirali_kitap(client, kutuphaneci_token, uye_token, uye2_token)
    _iade_al(client, kutuphaneci_token, odunc["id"])  # hazır + bekleyen rezervasyon var
    cevap = client.delete(f"/kitaplar/{kitap['id']}", headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == KITAP_SILINEMEZ


def test_nushasiz_kitabin_rezervasyon_gecmisi_korunur(client, kutuphaneci_token, uye_token):
    # Hiç nüshası yok, tek rezervasyon iptal edilmiş: yine de silinmez, geçmiş kalır.
    kitap = _kitap_ekle(client, kutuphaneci_token)
    rez = _rezerve_et(client, uye_token, kitap["id"]).json()
    client.delete(f"/rezervasyonlar/{rez['id']}", headers=_baslik(uye_token))

    cevap = client.delete(f"/kitaplar/{kitap['id']}", headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 409
    assert cevap.json()["detail"] == KITAP_SILINEMEZ
    assert _rezervasyon_durumu(client, uye_token, rez["id"]) == "iptal"


def test_gecmisi_olmayan_kitap_nushalariyla_silinir(client, kutuphaneci_token):
    kitap = _kitap_ekle(client, kutuphaneci_token)
    _nusha_ekle(client, kutuphaneci_token, kitap["id"], "G1")
    _nusha_ekle(client, kutuphaneci_token, kitap["id"], "G2")
    assert client.delete(f"/kitaplar/{kitap['id']}",
                         headers=_baslik(kutuphaneci_token)).status_code == 204
    assert client.get(f"/kitaplar/{kitap['id']}").status_code == 404


# --- Rafta sayısı -----------------------------------------------------------


def test_ayrilan_nusha_rafta_sayilmaz(client, kutuphaneci_token, uye_token, uye2_token):
    kitap, nusha, odunc, _, _ = _sirali_kitap(client, kutuphaneci_token, uye_token, uye2_token)
    _iade_al(client, kutuphaneci_token, odunc["id"])

    detay = client.get(f"/kitaplar/{kitap['id']}").json()
    assert detay["raftaSayisi"] == 0
    assert detay["nushalar"][0]["durum"] == "rafta"  # Z4: nüsha rafta
    assert detay["nushalar"][0]["ayrildi"] is True
    liste = client.get("/kitaplar").json()
    oge = next(k for k in liste if k["id"] == kitap["id"])
    assert oge["raftaSayisi"] == 0 and oge["nushaSayisi"] == 1


def test_tek_nusha_ayrilmisken_baskasi_rezerve_edebilir(client, kutuphaneci_token, uye_token,
                                                        _tohum_kullanicilar):
    _, _, uye2 = _tohum_kullanicilar
    uye3_id = _ucuncu_uye(client)
    kitap, _, odunc = _oduncteki_kitap(client, kutuphaneci_token, uye3_id)
    _rezerve_et(client, uye_token, kitap["id"])
    _iade_al(client, kutuphaneci_token, odunc["id"])  # nüsha uye1'e ayrıldı, rafta ama dolu
    uye2_token = client.post(
        "/auth/token", data={"username": "260002", "password": "uye123"}
    ).json()["access_token"]
    assert _rezerve_et(client, uye2_token, kitap["id"]).status_code == 201


# --- Aynı nüsha iki kişiye ayrılamaz ----------------------------------------


def test_ayni_nusha_iki_kisiye_ayrilamaz(client, kutuphaneci_token, uye_token, uye2_token):
    """Mantık: iade nüshayı yalnız ilk kişiye ayırır; ikinci kişi bekliyor kalır."""
    kitap, nusha, odunc, rez1, rez2 = _sirali_kitap(client, kutuphaneci_token, uye_token,
                                                    uye2_token)
    _iade_al(client, kutuphaneci_token, odunc["id"])
    # Aynı nüshayı yeniden "rafa koymak" ikinci bir ayırma yapmaz.
    cevap = client.patch(f"/nushalar/{nusha['id']}", json={"durum": "rafta"},
                         headers=_baslik(kutuphaneci_token))
    assert cevap.json()["ayrilanOgrenciNo"] == "260001"  # hâlâ aynı kişi
    assert _rezervasyon_durumu(client, uye_token, rez1["id"]) == "hazir"
    assert _rezervasyon_durumu(client, uye2_token, rez2["id"]) == "bekliyor"
    takip = client.get("/rezervasyonlar", headers=_baslik(kutuphaneci_token)).json()
    assert [r["durum"] for r in takip if r["kitapId"] == kitap["id"]].count("hazir") == 1


def test_ayni_nushaya_ikinci_hazir_veritabaninda_reddedilir(
    client, kutuphaneci_token, uye_token, uye2_token, test_db_session_fabrikasi
):
    """Son güvence: kısmi UNIQUE indeks (durum = hazir iken nusha_id tekil)."""
    _, nusha, odunc, _, rez2 = _sirali_kitap(client, kutuphaneci_token, uye_token, uye2_token)
    _iade_al(client, kutuphaneci_token, odunc["id"])  # rez1 hazır, nüsha ona ayrıldı

    with test_db_session_fabrikasi() as db:
        ikinci = db.get(RezervasyonDB, rez2["id"])
        ikinci.durum = "hazir"
        ikinci.nusha_id = nusha["id"]
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
