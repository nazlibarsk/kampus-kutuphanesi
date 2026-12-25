import { useContext } from 'react';
import { OturumContext } from '../context/OturumContext.tsx';

// useContext(OturumContext)'i sarar: Provider DIŞINDA çağrılırsa belirsiz bir
// çalışma zamanı hatası yerine açık, anlaşılır bir hata fırlatır.
export function useOturum() {
  const baglam = useContext(OturumContext);
  if (!baglam) {
    throw new Error('useOturum() yalnızca OturumProvider içinde kullanılabilir.');
  }
  return baglam;
}
