import { Link } from 'react-router';
import { bildirimCumlesi } from '../context/BildirimContext.tsx';
import { useBildirim } from '../hooks/useBildirim.ts';

// Canlı bildirim kartları (E1): sağ altta (telefonda altta, tam genişlik). Her kartta
// "<kitap> senin için ayrıldı", "Hesabım'a git" bağlantısı ve kapatma düğmesi var.
// Ekran okuyucu: role="status" bölgesi sayfada HEP durur (sonradan eklenen bölge okunmayabilir);
// yeni bildirim gelince içindeki cümle değişir ve okunur. Kartların kendisi bu bölgenin dışında,
// yoksa bağlantı ve düğme metni de okunurdu.
export function BildirimAlani() {
  const { bildirimler, duyuru, kapat } = useBildirim();

  return (
    <>
      <div className="ekran-okuyucu" role="status">
        {duyuru}
      </div>
      {bildirimler.length > 0 && (
        <section className="bildirim-alani" aria-label="Bildirimler">
          {bildirimler.map((b) => (
            <div key={b.rezervasyonId} className="bildirim-karti">
              <p className="bildirim-metni">
                <strong>{b.kitapBaslik}</strong> senin için ayrıldı
              </p>
              <div className="bildirim-eylemler">
                {/* Gidince kart kapanır; Hesabım zaten açıksa liste kendiliğinden yenilendi */}
                <Link to="/hesabim" onClick={() => kapat(b.rezervasyonId)}>
                  Hesabım'a git
                </Link>
                <button
                  type="button"
                  className="bildirim-kapat"
                  onClick={() => kapat(b.rezervasyonId)}
                  aria-label={`Bildirimi kapat: ${bildirimCumlesi(b.kitapBaslik)}`}
                >
                  <span aria-hidden="true">×</span>
                </button>
              </div>
            </div>
          ))}
        </section>
      )}
    </>
  );
}
