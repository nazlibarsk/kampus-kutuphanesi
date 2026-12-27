// TABAN_URL'i WebSocket adresine çevirir (ders hafta13 kalıbı): http:// → ws://, https:// → wss://.
import { TABAN_URL } from './istemci.ts';

export function wsUrl(yol: string): string {
  return `${TABAN_URL.replace(/^http/, 'ws')}${yol}`;
}
