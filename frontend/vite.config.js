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
import { fileURLToPath, URL } from 'node:url';
export default defineConfig({
    plugins: [react()],
    resolve: {
        alias: {
            '@': fileURLToPath(new URL('./src', import.meta.url)),
        },
    },
    server: {
        port: 5173,
        proxy: { '/api': 'http://localhost:8000' },
    },
});
