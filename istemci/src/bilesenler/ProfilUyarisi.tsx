import type { ReactNode } from 'react';

interface ProfilUyarisiProps {
  aciklama: string;
  children?: ReactNode; // sağdaki bağlantı (Hesabım'da "Bilgilerimi tamamla")
}

// Profil eksikken Profilim ve Hesabım'da gösterilen uyarı kartı (kitap detayındaki
// durum kartıyla aynı görünüm, kahverengi kenar). Uyarı yazıyla da söylenir, yalnız renkle değil.
export function ProfilUyarisi({ aciklama, children }: ProfilUyarisiProps) {
  return (
    <div className="durum-karti durum-kahve profil-uyarisi">
      <div className="durum-karti-metin">
        <p className="durum-karti-baslik">Hoş geldin! Önce bilgilerini tamamla</p>
        <p className="satir-alt">{aciklama}</p>
      </div>
      {children}
    </div>
  );
}
