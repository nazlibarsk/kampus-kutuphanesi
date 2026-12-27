import { useContext } from 'react';
import { BildirimContext } from '../context/BildirimContext.tsx';

// useOturum gibi: BildirimProvider DIŞINDA çağrılırsa açık bir hata fırlatır.
export function useBildirim() {
  const baglam = useContext(BildirimContext);
  if (!baglam) {
    throw new Error('useBildirim() yalnızca BildirimProvider içinde kullanılabilir.');
  }
  return baglam;
}
