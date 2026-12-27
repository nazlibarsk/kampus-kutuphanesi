"""Kitap CRUD rotaları ve bir kitaba nüsha ekleme."""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.bagimliliklar import get_current_kutuphaneci, get_depo
from app.depo import Depo
from app.modeller import Kitap, KitapDetay, KitapListeOgesi, KitapOlustur, NushaIslemSonucu, NushaOlustur
from app.orm_modeller import KullaniciDB
from app.ws.bildirim import hazir_bildir

router = APIRouter(prefix="/kitaplar", tags=["kitaplar"])


@router.get("", response_model=list[KitapListeOgesi])
def kitap_liste(
    kategori: str | None = None,
    q: str | None = Query(None, max_length=100),
    sayfa: int = Query(1, ge=1),
    boyut: int = Query(20, ge=1, le=100),
    depo: Depo = Depends(get_depo),
) -> list[KitapListeOgesi]:
    """Katalog: herkese açık. `boyut` en çok 100 (çok büyük istekleri engeller).
    Ön yüz, dönen liste `boyut`'tan kısaysa son sayfada olduğunu anlar.
    `q` (ek puan E4): başlık ya da yazarda geçen kitaplar, kategori ve sayfalamayla birlikte;
    büyük/küçük harf ve Türkçe harfler fark etmez ("kurk" → Kürk). En çok 100 karakter (422).
    Her kitapta yalnız okunur `nushaSayisi` ve `raftaSayisi` (kütüphaneci paneli)."""
    return depo.kitap_listele(sayfa=sayfa, boyut=boyut, kategori=kategori, q=q)


# Sabit yollu rota `/{kitap_id}`'den ÖNCE: yoksa "yakinda" kitap kimliği sanılırdı (422).
@router.get("/yakinda", response_model=list[Kitap])
def kitaplar_yakinda(
    _: KullaniciDB = Depends(get_current_kutuphaneci),
    depo: Depo = Depends(get_depo),
) -> list[Kitap]:
    """Yalnız kütüphaneci: yakında gelecek kitaplar (beklenen tarihi dolu, hiç nüshası yok),
    en yakın tarih üstte. Ödevin uç nokta tablosunda yok, ek uç nokta."""
    return depo.yakinda_listele()


# "Bugün ne okusam?": sabit yollu, `/{kitap_id}`'den ÖNCE (yoksa "oneri" kimlik sanılırdı).
@router.get("/oneri", response_model=KitapDetay)
def kitap_oneri(
    kategori: str | None = None,
    haric: int | None = None,
    depo: Depo = Depends(get_depo),
) -> KitapDetay:
    """Herkese açık: rafta, kimseye ayrılmamış nüshası olan kitaplardan rastgele biri (kitap
    detayıyla aynı cevap). Yakında gelecekler ve rafta olmayanlar gelmez. `haric`: son gösterilen
    kitabın kimliği, tekrar gelmez (uygun tek kitap oysa yine o gelir). Uygun kitap yoksa 404.
    Ödevin uç nokta tablosunda yok, ek uç nokta."""
    kitap = depo.kitap_oneri_getir(kategori=kategori, haric=haric)
    if kitap is None:
        raise HTTPException(status_code=404, detail="Bu türde şu an rafta kitap yok")
    return kitap


@router.get("/{kitap_id}", response_model=KitapDetay)
def kitap_detay(kitap_id: int, depo: Depo = Depends(get_depo)) -> KitapDetay:
    """Kitap + nüshaları + rafta sayısı: herkese açık."""
    kitap = depo.kitap_detay_getir(kitap_id)
    if kitap is None:
        raise HTTPException(status_code=404, detail="Kitap bulunamadı")
    return kitap


@router.post("", response_model=Kitap, status_code=201)
def kitap_olustur(
    veri: KitapOlustur,
    _: KullaniciDB = Depends(get_current_kutuphaneci),
    depo: Depo = Depends(get_depo),
) -> Kitap:
    return depo.kitap_ekle(veri)


@router.put("/{kitap_id}", response_model=Kitap)
def kitap_guncelle(
    kitap_id: int,
    veri: KitapOlustur,
    _: KullaniciDB = Depends(get_current_kutuphaneci),
    depo: Depo = Depends(get_depo),
) -> Kitap:
    return depo.kitap_guncelle(kitap_id, veri)


@router.delete("/{kitap_id}", status_code=204)
def kitap_sil(
    kitap_id: int,
    _: KullaniciDB = Depends(get_current_kutuphaneci),
    depo: Depo = Depends(get_depo),
) -> None:
    depo.kitap_sil(kitap_id)


@router.post("/{kitap_id}/nushalar", response_model=NushaIslemSonucu, status_code=201)
def nusha_olustur(
    kitap_id: int,
    veri: NushaOlustur,
    _: KullaniciDB = Depends(get_current_kutuphaneci),
    depo: Depo = Depends(get_depo),
) -> NushaIslemSonucu:
    """Yeni nüsha rafta başlar; kitabı bekleyen varsa ilk kişiye ayrılır (`ayrilanOgrenciNo`)
    ve ona canlı bildirim gider."""
    sonuc = depo.nusha_ekle(kitap_id, veri)
    hazir_bildir(depo)
    return sonuc
