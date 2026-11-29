import { fileURLToPath } from 'node:url';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

// P4D_BASE lets the app be served under a sub-path (e.g. /patient4d/ behind the
// WintEHR reverse proxy). All URLs in the app are relative to this base, so the
// same build works standalone and embedded.
const base = (process.env.P4D_BASE ?? '/').replace(/\/?$/, '/');
const apiTarget = process.env.P4D_API_URL ?? 'http://localhost:8010';
const repoRoot = fileURLToPath(new URL('../..', import.meta.url));

export default defineConfig({
  base,
  plugins: [react()],
  // Placeholder meshes and images are served from the site root in fixture mode.
  publicDir: fileURLToPath(new URL('../../fixtures/assets', import.meta.url)),
  resolve: {
    alias: { '@fixtures': fileURLToPath(new URL('../../fixtures', import.meta.url)) },
  },
  server: {
    port: Number(process.env.P4D_WEB_PORT ?? 5180),
    strictPort: true,
    fs: { allow: [repoRoot] },
    proxy: {
      [`${base}api`]: {
        target: apiTarget,
        changeOrigin: true,
        rewrite: (path) => path.slice(base.length - 1),
      },
    },
  },
  test: {
    environment: 'jsdom',
    include: ['src/**/*.test.{ts,tsx}'],
  },
});
