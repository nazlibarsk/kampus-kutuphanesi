import { BrowserRouter, Route, Routes } from 'react-router';
import { Duzen } from './bilesenler/Duzen.tsx';
import { KatalogSayfasi } from './sayfalar/KatalogSayfasi.tsx';
import { BulunamadiSayfasi } from './sayfalar/BulunamadiSayfasi.tsx';

// Bildirimsel router: tüm sayfalar ortak Duzen'in (nav + <Outlet />) içinde.
// Kitap detayı, giriş/kayıt, Hesabım ve Kütüphaneci Paneli rotaları
// sonraki adımlarda eklenecek (OturumProvider Adım 10'da dışa sarılacak).
export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Duzen />}>
          <Route index element={<KatalogSayfasi />} />
          <Route path="*" element={<BulunamadiSayfasi />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
