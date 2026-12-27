import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import './style.css';
import { App } from './App.tsx';
import { SITE_ADI } from './site.ts';

// Sekme başlığı adın tek yerinden (site.ts) gelir.
document.title = SITE_ADI;

// createRoot ile App bileşenini #root'a, StrictMode içinde bağlar.
createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
