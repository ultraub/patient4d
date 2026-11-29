import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './App';
import { setDataSource } from './data';
import { createStandaloneDataSource } from './data/standalone';

setDataSource(createStandaloneDataSource());

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
