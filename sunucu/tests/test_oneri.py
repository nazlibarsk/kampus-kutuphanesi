""""Bugün ne okusam?" testleri: `GET /kitaplar/oneri?kategori=&haric=`.

Öneri rastgele seçilir; testler rastgeleliğe bağlı kalmasın diye her senaryoda uygun kitap
kümesi tek sonuç bırakacak şekilde kurulur, ya da istek tekrarlanıp HER sonucun kurala uyduğu
denetlenir (hangi kitap seçilirse seçilsin test aynı sonucu verir).
"""

from datetime import date, timedelta

from tests.test_rezervasyonlar import _baslik, _iade_al, _odunc_ver, _rezerve_et, _ucuncu_uye

YOK = "Bu türde şu an rafta kitap yok"
TEKRAR = 20  # rastgele seçimin her sonucunu denetlemek için istek sayısı


def _kitap(client, kt, isbn, kategori="Roman", **ek):
    govde = {"baslik": f"Kitap {isbn}", "yazar": "Yazar", "isbn": isbn, "yayinYili": 2000,
             "kategori": kategori, **ek}
    cevap = client.post("/kitaplar", json=govde, headers=_baslik(kt))
    assert cevap.status_code == 201
    return cevap.json()


def _nusha(client, kt, kitap_id, barkod):
    cevap = client.post(f"/kitaplar/{kitap_id}/nushalar", json={"barkod": barkod}, headers=_baslik(kt))
    assert cevap.status_code == 201
    return cevap.json()


def _oneri(client, **parametreler):
    return client.get("/kitaplar/oneri", params=parametreler)


def _oneri_kimlikleri(client, **parametreler):
    """İsteği tekrarlar; gelen kitap kimliklerinin kümesini döner (hepsi 200 olmalı)."""
    kimlikler = set()
    for _ in range(TEKRAR):
        cevap = _oneri(client, **parametreler)
        assert cevap.status_code == 200
        kimlikler.add(cevap.json()["id"])
    return kimlikler


def test_yalniz_rafta_kitap_gelir_odunctedeki_ayrilmis_yakindaki_gelmez(
    client, kutuphaneci_token, uye_token, uye2_token, _tohum_kullanicilar
):
    kt = kutuphaneci_token
    _, uye1, _ = _tohum_kullanicilar
    rafta = _kitap(client, kt, "1")
    _nusha(client, kt, rafta["id"], "R1")

    oduncte = _kitap(client, kt, "2")
    n2 = _nusha(client, kt, oduncte["id"], "O1")
    assert _odunc_ver(client, kt, n2["id"], uye1.id).status_code == 201

    kayip = _kitap(client, kt, "3")
    n3 = _nusha(client, kt, kayip["id"], "K1")
    client.patch(f"/nushalar/{n3['id']}", json={"durum": "kayip"}, headers=_baslik(kt))

    # Tek nüshası sıradaki öğrenciye ayrılmış (rafta ama hazır rezervasyonlu)
    ayrilmis = _kitap(client, kt, "4")
    n4 = _nusha(client, kt, ayrilmis["id"], "A1")
    odunc = _odunc_ver(client, kt, n4["id"], _ucuncu_uye(client)).json()
    assert _rezerve_et(client, uye2_token, ayrilmis["id"]).status_code == 201
    assert _iade_al(client, kt, odunc["id"]).json()["ayrilanOgrenciNo"] == "260002"

    yakinda = _kitap(client, kt, "5", beklenenTarih=(date.today() + timedelta(days=10)).isoformat())
    _kitap(client, kt, "6")  # hiç nüshası yok

    assert _oneri_kimlikleri(client) == {rafta["id"]}
    # Cevap kitap detayıyla aynı
    cevap = _oneri(client).json()
    assert cevap == client.get(f"/kitaplar/{rafta['id']}").json()
    assert cevap["raftaSayisi"] == 1
    assert yakinda["id"] not in _oneri_kimlikleri(client)


def test_ayrilmis_yaninda_bos_nushasi_olan_kitap_gelir(client, kutuphaneci_token, uye2_token):
    kt = kutuphaneci_token
    kitap = _kitap(client, kt, "1")
    n1 = _nusha(client, kt, kitap["id"], "A1")
    odunc = _odunc_ver(client, kt, n1["id"], _ucuncu_uye(client)).json()
    _rezerve_et(client, uye2_token, kitap["id"])
    _iade_al(client, kt, odunc["id"])  # A1 260002'ye ayrıldı
    assert _oneri(client).status_code == 404
    _nusha(client, kt, kitap["id"], "A2")  # bekleyen kalmadı: A2 boşta
    cevap = _oneri(client)
    assert cevap.status_code == 200
    assert cevap.json()["id"] == kitap["id"]
    assert cevap.json()["raftaSayisi"] == 1


def test_kategoriye_gore(client, kutuphaneci_token):
    kt = kutuphaneci_token
    roman = _kitap(client, kt, "1", "Roman")
    bilim = _kitap(client, kt, "2", "Bilim")
    _nusha(client, kt, roman["id"], "R1")
    _nusha(client, kt, bilim["id"], "B1")
    assert _oneri_kimlikleri(client, kategori="Bilim") == {bilim["id"]}
    assert _oneri_kimlikleri(client, kategori="Roman") == {roman["id"]}
    # Kategorisiz: ikisi de uygun, gelen her zaman bunlardan biri
    assert _oneri_kimlikleri(client) <= {roman["id"], bilim["id"]}


def test_haric_son_gosterilen_tekrar_gelmez(client, kutuphaneci_token):
    kt = kutuphaneci_token
    birinci = _kitap(client, kt, "1")
    ikinci = _kitap(client, kt, "2")
    _nusha(client, kt, birinci["id"], "R1")
    _nusha(client, kt, ikinci["id"], "R2")
    assert _oneri_kimlikleri(client, haric=birinci["id"]) == {ikinci["id"]}
    assert _oneri_kimlikleri(client, haric=ikinci["id"]) == {birinci["id"]}


def test_uygun_tek_kitapsa_haric_olsa_da_o_gelir(client, kutuphaneci_token):
    kt = kutuphaneci_token
    tek = _kitap(client, kt, "1", "Bilim")
    _nusha(client, kt, tek["id"], "B1")
    baska_tur = _kitap(client, kt, "2", "Roman")
    _nusha(client, kt, baska_tur["id"], "R1")
    assert _oneri_kimlikleri(client, kategori="Bilim", haric=tek["id"]) == {tek["id"]}


def test_uygun_kitap_yoksa_404(client, kutuphaneci_token):
    kt = kutuphaneci_token
    assert _oneri(client).json()["detail"] == YOK  # hiç kitap yok
    roman = _kitap(client, kt, "1", "Roman")
    _nusha(client, kt, roman["id"], "R1")
    for parametreler in ({"kategori": "Şiir"}, {"kategori": "Olmayan tür"}):
        cevap = _oneri(client, **parametreler)
        assert cevap.status_code == 404
        assert cevap.json()["detail"] == YOK


def test_oneri_girissiz_acik_ve_haric_sayi_olmali(client, kutuphaneci_token):
    roman = _kitap(client, kutuphaneci_token, "1")
    _nusha(client, kutuphaneci_token, roman["id"], "R1")
    assert _oneri(client).status_code == 200  # token yok
    assert _oneri(client, haric="abc").status_code == 422
