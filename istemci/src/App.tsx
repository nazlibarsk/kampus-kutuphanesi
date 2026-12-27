import { BrowserRouter, Route, Routes } from 'react-router';
import { OturumProvider } from './context/OturumContext.tsx';
import { ProfilProvider } from './context/ProfilContext.tsx';
import { BildirimProvider } from './context/BildirimContext.tsx';
import { Duzen } from './bilesenler/Duzen.tsx';
import { KorumaliRota } from './bilesenler/KorumaliRota.tsx';
import { KatalogSayfasi } from './sayfalar/KatalogSayfasi.tsx';
import { KitapDetaySayfasi } from './sayfalar/KitapDetaySayfasi.tsx';
import { KitapHakkindaSayfasi } from './sayfalar/KitapHakkindaSayfasi.tsx';
import { OneriSayfasi } from './sayfalar/OneriSayfasi.tsx';
import { GirisSayfasi } from './sayfalar/GirisSayfasi.tsx';
import { KayitSayfasi } from './sayfalar/KayitSayfasi.tsx';
import { HesabimSayfasi } from './sayfalar/HesabimSayfasi.tsx';
import { OduncDetaySayfasi } from './sayfalar/OduncDetaySayfasi.tsx';
import { ProfilSayfasi } from './sayfalar/ProfilSayfasi.tsx';
import { OkurLigiSayfasi } from './sayfalar/OkurLigiSayfasi.tsx';
import { KutuphaneciPaneli } from './sayfalar/KutuphaneciPaneli.tsx';
import { BulunamadiSayfasi } from './sayfalar/BulunamadiSayfasi.tsx';

// OturumProvider dışta: useOturum() her rotada (ör. Duzen'in nav'ı) kullanılabilsin.
// useTransitions={false}: React Router 8 adres değişikliğini varsayılan olarak
// startTransition ile (bekletilebilir) yapar. Çıkışta cikisYap() acil güncelleme
// olduğu için korumalı sayfa bir an "kullanıcı yok" haliyle çizilip /giris'e
// (geldigiYer ile) yönlendiriyordu. Kapatınca çıkış ve yönlendirme tek seferde çizilir.
export function App() {
  return (
    <BrowserRouter useTransitions={false}>
      <OturumProvider>
        {/* ProfilProvider oturumu kullanır, bu yüzden OturumProvider'ın içinde */}
        <ProfilProvider>
        {/* Canlı bildirim (E1) oturumu kullanır; uygulama boyunca tek WebSocket bağlantısı */}
        <BildirimProvider>
        <Routes>
          <Route element={<Duzen />}>
            <Route index element={<KatalogSayfasi />} />
            <Route path="kitaplar/:id" element={<KitapDetaySayfasi />} />
            <Route path="kitaplar/:id/hakkinda" element={<KitapHakkindaSayfasi />} />
            {/* "Bugün ne okusam?": ziyaretçi dahil herkese açık */}
            <Route path="ne-okusam" element={<OneriSayfasi />} />
            <Route path="giris" element={<GirisSayfasi />} />
            <Route path="kayit" element={<KayitSayfasi />} />
            <Route
              path="hesabim"
              element={
                // Kütüphanecinin Hesabım'ı yok: panele yönlenir (sunucu yetkileri aynı)
                <KorumaliRota kutuphaneciPanele>
                  <HesabimSayfasi />
                </KorumaliRota>
              }
            />
            <Route
              path="hesabim/oduncler/:id"
              element={
                <KorumaliRota kutuphaneciPanele>
                  <OduncDetaySayfasi />
                </KorumaliRota>
              }
            />
            <Route
              path="okur-ligi"
              element={
                // Yalnız öğrenci; kütüphaneciye "yetki yok" mesajı (sunucu da 403)
                <KorumaliRota rolGerekli="uye">
                  <OkurLigiSayfasi />
                </KorumaliRota>
              }
            />
            <Route
              path="profil"
              element={
                // Öğrenci ve kütüphaneci kendi profilini görür (sayfa role göre değişir)
                <KorumaliRota>
                  <ProfilSayfasi />
                </KorumaliRota>
              }
            />
            <Route
              path="kutuphaneci"
              element={
                <KorumaliRota rolGerekli="kutuphaneci">
                  <KutuphaneciPaneli />
                </KorumaliRota>
              }
            />
            <Route path="*" element={<BulunamadiSayfasi />} />
          </Route>
        </Routes>
        </BildirimProvider>
        </ProfilProvider>
      </OturumProvider>
    </BrowserRouter>
  );
}
