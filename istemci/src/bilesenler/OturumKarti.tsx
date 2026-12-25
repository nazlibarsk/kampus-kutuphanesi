import type { ReactNode } from 'react';

export type OturumRengi = 'lacivert' | 'yesil';

interface OturumKartiProps {
  renk: OturumRengi;
  desen: 'halka' | 'daire'; // soldaki alanın CSS deseni (kapaklardakiyle aynı)
  baslik: string;
  aciklama: string;
  maddeler?: string[]; // açıklamanın altında isteğe bağlı liste (kayıt sayfası)
  children: ReactNode; // sağdaki form
}

// Giriş ve kayıt formlarının iki parçalı kartı: solda renkli alan (başlık + açıklama),
// sağda form. Geniş ekranda yan yana, dar ekranda alt alta.
export function OturumKarti({ renk, desen, baslik, aciklama, maddeler, children }: OturumKartiProps) {
  return (
    <div className={`oturum-karti oturum-${renk}`}>
      {/* Liste varsa (kayıt) başlık üstte, liste altta; yoksa (giriş) başlık altta */}
      <div className={`oturum-karti-sol desen-${desen}${maddeler ? ' oturum-karti-sol-liste' : ''}`}>
        <div>
          <h2>{baslik}</h2>
          <p>{aciklama}</p>
        </div>
        {maddeler && (
          <ul>
            {maddeler.map((madde) => (
              <li key={madde}>{madde}</li>
            ))}
          </ul>
        )}
      </div>
      <div className="oturum-karti-sag">{children}</div>
    </div>
  );
}
