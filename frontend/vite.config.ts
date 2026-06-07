/**
 * KrishiNect - vite.config.ts
 *
 * Purpose: Vite bundler configuration
 * Responsibilities: Dev server, aliases, React plugin
 * Future Dependencies: main.tsx
 * TODO: Proxy /api to backend in dev
 */

import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { '@': path.resolve(__dirname, 'src') } },
  server: {
    port: 5173,
    // TODO: proxy: { '/api': 'http://localhost:8000' }
  },
});
