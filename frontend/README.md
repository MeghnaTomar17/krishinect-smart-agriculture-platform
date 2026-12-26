# Frontend

## Purpose

Single-page application for farmers, buyers, and future roles using React, TypeScript, and Vite.

## Contains

- `src/` – Pages, components, hooks, services, context, layouts, routes, types, utils
- `public/` – Static assets
- `package.json`, `tsconfig.json`, `vite.config.ts`, `Dockerfile`

## Development and quality checks

Use Node 24 and npm with the committed `package-lock.json`:

```powershell
npm ci
npm run dev
npm run lint
npm run test
npm run build
```

Tests use Vitest, React Testing Library, jsdom, and axe-core. Set `VITE_API_URL` only when the API is hosted on a different origin; by default browser requests are same-origin and Vite proxies `/api` to `127.0.0.1:8000` in development.

Vite is pinned to 6.4.6 for the selected Vitest 5.1 compatibility requirement; React 18 and TypeScript 5 remain on the existing major versions.

## Responsibilities

- User-facing dashboards, marketplace, mandi prices, maps, messaging, profile
- API integration via Axios service layer
- Auth state and protected routing

## Future Expansion

- PWA, i18n, analytics dashboards, real-time WebSocket messaging
- Integration with Phase 2 AI assistant UI
