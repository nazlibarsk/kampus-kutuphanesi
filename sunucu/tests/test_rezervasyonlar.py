"""Rezervasyon testleri (ödev Z6, §1.5) ve ödünçle etkileşim (üye rezerve ettiği kitabı alınca
rezervasyonu `tamamlandi` olur)."""

KITAP = {"baslik": "Tutunamayanlar", "yazar": "Oğuz Atay",
         "yayinYili": 1972, "kategori": "Roman"}


def _baslik(token):
    return {"Authorization": f"Bearer {token}"}


def _kitap_ekle(client, kt, isbn="1"):
    return client.post("/kitaplar", json={**KITAP, "isbn": isbn}, headers=_baslik(kt)).json()


def _nusha_ekle(client, kt, kitap_id, barkod):
    cevap = client.post(f"/kitaplar/{kitap_id}/nushalar", json={"barkod": barkod},
                        headers=_baslik(kt))
    return cevap.json()


def _odunc_ver(client, kt, nusha_id, kullanici_id):
    return client.post("/oduncler", json={"nushaId": nusha_id, "kullaniciId": kullanici_id},
                       headers=_baslik(kt))


def _iade_al(client, kt, odunc_id):
    return client.post(f"/oduncler/{odunc_id}/iade", headers=_baslik(kt))


def _rezerve_et(client, token, kitap_id):
    return client.post("/rezervasyonlar", json={"kitapId": kitap_id}, headers=_baslik(token))


def _oduncteki_kitap(client, kt, odunc_alan_id, isbn="1", barkod="B1"):
    """Tek nüshalı bir kitap ekleyip nüshayı ödünç verir (rafta nüsha kalmaz).
    (kitap, nusha, odunc) döner."""
    kitap = _kitap_ekle(client, kt, isbn)
    nusha = _nusha_ekle(client, kt, kitap["id"], barkod)
    odunc = _odunc_ver(client, kt, nusha["id"], odunc_alan_id).json()
    return kitap, nusha, odunc


def _ucuncu_uye(client):
    """Kitabı elinde tutacak üçüncü bir üye (uye1 ve uye2 sırada bekleyebilsin diye).
    Ödünç alabilmesi için profili de doldurulur (profili eksik üyeye ödünç 409)."""
    cevap = client.post("/auth/kayit", json={"kullaniciAdi": "260003", "sifre": "uye123"})
    token = client.post(
        "/auth/token", data={"username": "260003", "password": "uye123"}
    ).json()["access_token"]
    # Öğrenci numarası kayıttan gelir; öteki bilgiler doldurulur.
    profil = {"adSoyad": "Can Öz", "fakulte": "Fen Edebiyat Fakültesi", "bolum": "Fizik",
              "sinif": "1. sınıf", "ePosta": "can.oz@example.com"}
    assert client.put("/profil", json=profil, headers=_baslik(token)).status_code == 200
    return cevap.json()["id"]


def _rezervasyon_durumu(client, token, rez_id):
    benim = client.get("/rezervasyonlar/benim", headers=_baslik(token)).json()
    return next(r["durum"] for r in benim if r["id"] == rez_id)


# --- Yetki ------------------------------------------------------------------


def test_tokensiz_rezervasyon_401(client):
    assert client.post("/rezervasyonlar", json={"kitapId": 1}).status_code == 401
    assert client.get("/rezervasyonlar/benim").status_code == 401
    assert client.delete("/rezervasyonlar/1").status_code == 401


def test_kutuphaneci_rezervasyon_yapamaz_403(client, kutuphaneci_token, _tohum_kullanicilar):
    _, _, uye2 = _tohum_kullanicilar
    kitap, _, _ = _oduncteki_kitap(client, kutuphaneci_token, uye2.id)
    assert _rezerve_et(client, kutuphaneci_token, kitap["id"]).status_code == 403


# --- Rezervasyon yapma ------------------------------------------------------


def test_olmayan_kitaba_rezervasyon_404(client, uye_token):
    assert _rezerve_et(client, uye_token, 999).status_code == 404


def test_rafta_nusha_varken_rezervasyon_409(client, kutuphaneci_token, uye_token):
    kitap = _kitap_ekle(client, kutuphaneci_token)
    _nusha_ekle(client, kutuphaneci_token, kitap["id"], "B1")
    assert _rezerve_et(client, uye_token, kitap["id"]).status_code == 409


def test_rezervasyon_201_bekliyor_kitap_baslik(client, kutuphaneci_token, uye_token,
                                               _tohum_kullanicilar):
    _, uye1, uye2 = _tohum_kullanicilar
    kitap, _, _ = _oduncteki_kitap(client, kutuphaneci_token, uye2.id)

    cevap = _rezerve_et(client, uye_token, kitap["id"])
    assert cevap.status_code == 201
    rezervasyon = cevap.json()
    assert rezervasyon["durum"] == "bekliyor"
    assert rezervasyon["kitapBaslik"] == "Tutunamayanlar"
    assert rezervasyon["kullaniciId"] == uye1.id  # gövdeden değil token'dan


def test_hic_nushasi_olmayan_kitaba_rezervasyon_201(client, kutuphaneci_token, uye_token):
    # Rafta nüsha yoksa (hiç nüsha olmasa bile) rezervasyon yapılabilir: Z6'nın tek koşulu bu.
    kitap = _kitap_ekle(client, kutuphaneci_token)
    assert _rezerve_et(client, uye_token, kitap["id"]).status_code == 201


def test_ayni_kitap_ikinci_rezervasyon_409(client, kutuphaneci_token, uye_token,
                                           _tohum_kullanicilar):
    _, _, uye2 = _tohum_kullanicilar
    kitap, _, _ = _oduncteki_kitap(client, kutuphaneci_token, uye2.id)
    assert _rezerve_et(client, uye_token, kitap["id"]).status_code == 201
    ikinci = _rezerve_et(client, uye_token, kitap["id"])
    assert ikinci.status_code == 409
    assert ikinci.json()["detail"] == "Zaten sıradasın"


# --- İptal ve sahiplik ------------------------------------------------------


def test_baskasinin_rezervasyonu_403(client, kutuphaneci_token, uye_token, uye2_token):
    kitap = _kitap_ekle(client, kutuphaneci_token)  # nüshasız: rezerve edilebilir
    rez = _rezerve_et(client, uye_token, kitap["id"]).json()

    cevap = client.delete(f"/rezervasyonlar/{rez['id']}", headers=_baslik(uye2_token))
    assert cevap.status_code == 403
    assert _rezervasyon_durumu(client, uye_token, rez["id"]) == "bekliyor"  # değişmedi


def test_kutuphaneci_baskasinin_rezervasyonunu_iptal_edemez_403(client, kutuphaneci_token,
                                                                uye_token):
    kitap = _kitap_ekle(client, kutuphaneci_token)
    rez = _rezerve_et(client, uye_token, kitap["id"]).json()
    cevap = client.delete(f"/rezervasyonlar/{rez['id']}", headers=_baslik(kutuphaneci_token))
    assert cevap.status_code == 403


def test_kendi_rezervasyonunu_iptal_204_kayit_kalir(client, kutuphaneci_token, uye_token):
    kitap = _kitap_ekle(client, kutuphaneci_token)
    rez = _rezerve_et(client, uye_token, kitap["id"]).json()

    cevap = client.delete(f"/rezervasyonlar/{rez['id']}", headers=_baslik(uye_token))
    assert cevap.status_code == 204
    # Silinmedi, durumu iptal:
    assert _rezervasyon_durumu(client, uye_token, rez["id"]) == "iptal"


def test_iptal_edilmis_tekrar_iptal_409(client, kutuphaneci_token, uye_token):
    kitap = _kitap_ekle(client, kutuphaneci_token)
    rez = _rezerve_et(client, uye_token, kitap["id"]).json()
    client.delete(f"/rezervasyonlar/{rez['id']}", headers=_baslik(uye_token))

    ikinci = client.delete(f"/rezervasyonlar/{rez['id']}", headers=_baslik(uye_token))
    assert ikinci.status_code == 409
    assert ikinci.json()["detail"] == "Bu rezervasyon zaten kapanmış"


def test_olmayan_rezervasyon_iptal_404(client, uye_token):
    assert client.delete("/rezervasyonlar/999", headers=_baslik(uye_token)).status_code == 404


def test_iptal_sonrasi_yeniden_rezervasyon_201(client, kutuphaneci_token, uye_token):
    kitap = _kitap_ekle(client, kutuphaneci_token)
    rez = _rezerve_et(client, uye_token, kitap["id"]).json()
    client.delete(f"/rezervasyonlar/{rez['id']}", headers=_baslik(uye_token))
    assert _rezerve_et(client, uye_token, kitap["id"]).status_code == 201


# --- Listeler ---------------------------------------------------------------


def test_rezervasyonlar_benim_yalniz_kendi(client, kutuphaneci_token, uye_token, uye2_token):
    k1 = _kitap_ekle(client, kutuphaneci_token, isbn="1")
    k2 = _kitap_ekle(client, kutuphaneci_token, isbn="2")
    _rezerve_et(client, uye_token, k1["id"])
    _rezerve_et(client, uye2_token, k2["id"])

    benim = client.get("/rezervasyonlar/benim", headers=_baslik(uye_token))
    assert benim.status_code == 200
    assert [r["kitapId"] for r in benim.json()] == [k1["id"]]
    # /benim giriş yapan herkese açık (kişi yalnız kendi listesini görür); kütüphanecinin listesi boş.
    kutuphaneci = client.get("/rezervasyonlar/benim", headers=_baslik(kutuphaneci_token))
    assert kutuphaneci.status_code == 200
    assert kutuphaneci.json() == []


# --- Ödünçle etkileşim: rezerve eden üye kitabı alınca rezervasyonu tamamlandi olur ---


def _iki_uye_sirada(client, kt, uye_token, uye2_token):
    """uye3 kitabı elinde tutarken uye1 ve uye2 sıraya girer, sonra kitap iade edilir.
    (kitap, nusha, uye1_rez, uye2_rez) döner; nüsha artık rafta."""
    uye3_id = _ucuncu_uye(client)
    kitap, nusha, odunc = _oduncteki_kitap(client, kt, uye3_id)
    rez1 = _rezerve_et(client, uye_token, kitap["id"]).json()
    rez2 = _rezerve_et(client, uye2_token, kitap["id"]).json()
    assert _iade_al(client, kt, odunc["id"]).status_code == 200
    return kitap, nusha, rez1, rez2


def test_odunc_alinca_rezervasyon_tamamlandi_baskasininki_bekliyor(
    client, kutuphaneci_token, uye_token, uye2_token, _tohum_kullanicilar
):
    _, uye1, _ = _tohum_kullanicilar
    _, nusha, rez1, rez2 = _iki_uye_sirada(client, kutuphaneci_token, uye_token, uye2_token)

    assert _odunc_ver(client, kutuphaneci_token, nusha["id"], uye1.id).status_code == 201
    assert _rezervasyon_durumu(client, uye_token, rez1["id"]) == "tamamlandi"
    assert _rezervasyon_durumu(client, uye2_token, rez2["id"]) == "bekliyor"  # dokunulmadı


def test_tamamlanan_rezervasyondan_sonra_yeniden_rezervasyon_201(
    client, kutuphaneci_token, uye_token, uye2_token, _tohum_kullanicilar
):
    _, uye1, uye2 = _tohum_kullanicilar
    kitap, nusha, rez1, rez2 = _iki_uye_sirada(client, kutuphaneci_token, uye_token, uye2_token)

    # uye1 kitabı alır (rez1 → tamamlandi), sonra iade eder.
    odunc1 = _odunc_ver(client, kutuphaneci_token, nusha["id"], uye1.id).json()
    assert _iade_al(client, kutuphaneci_token, odunc1["id"]).status_code == 200
    # Kitabı uye2 alır (rez2 → tamamlandi); tek nüsha artık uye2'de, rafta değil.
    assert _odunc_ver(client, kutuphaneci_token, nusha["id"], uye2.id).status_code == 201
    assert _rezervasyon_durumu(client, uye_token, rez1["id"]) == "tamamlandi"
    assert _rezervasyon_durumu(client, uye2_token, rez2["id"]) == "tamamlandi"

    # "tamamlandi" aktif sayılmaz: uye1 yeniden sıraya girebilir.
    assert _rezerve_et(client, uye_token, kitap["id"]).status_code == 201


def test_odunc_basarisiz_olursa_rezervasyon_hazir_kalir(
    client, kutuphaneci_token, uye_token, uye2_token, _tohum_kullanicilar
):
    _, uye1, _ = _tohum_kullanicilar
    _, nusha, rez1, _ = _iki_uye_sirada(client, kutuphaneci_token, uye_token, uye2_token)
    # uye1'in limitini doldur (3 aktif ödünç):
    for i in range(2, 5):
        k = _kitap_ekle(client, kutuphaneci_token, isbn=str(i))
        n = _nusha_ekle(client, kutuphaneci_token, k["id"], f"L{i}")
        assert _odunc_ver(client, kutuphaneci_token, n["id"], uye1.id).status_code == 201

    cevap = _odunc_ver(client, kutuphaneci_token, nusha["id"], uye1.id)
    assert cevap.status_code == 409  # Ödünç limiti dolu
    # Ödünç kaydedilmedi; rezervasyon da değişmedi (aynı transaction): iadede ayrılmıştı, hazır kalır.
    assert _rezervasyon_durumu(client, uye_token, rez1["id"]) == "hazir"
