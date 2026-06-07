# KrishiNect – AI Powered Agricultural Intelligence Platform

KrishiNect is a modular, production-grade digital operating system for farmers, buyers, and future agricultural stakeholders. This repository contains the **Phase 1 MVP foundation** (architecture and placeholders only—no business logic yet) and **Phase 2 AI module placeholders**.

## Repository Layout

| Path | Purpose |
|------|---------|
| `backend/` | FastAPI application, PostgreSQL/PostGIS models, API routers, services |
| `frontend/` | React + TypeScript + Vite SPA |
| `ml-services/` | Future ML/AI microservice placeholders (Phase 2) |
| `infrastructure/` | Docker, Docker Compose, deployment configs |
| `datasets/` | Data staging area for future ML training |
| `docs/` | Architecture, API, database, deployment, GIS, roadmap |

## Phase 1 (MVP Foundation)

- Authentication (JWT, RBAC)
- Farmer & Buyer dashboards
- Marketplace (crop listings)
- Mandi price API layer
- GIS foundation (Leaflet + PostGIS)
- Internal messaging
- Docker deployment

## Phase 2 (Placeholders Only)

AI modules exist as documented placeholders under `backend/app/ai_modules/` and `ml-services/`. Do not implement models until Phase 2.

## Quick Start (After Implementation)

```bash
# From repository root
cd infrastructure
docker compose up --build
```

See [docs/deployment-guide.md](docs/deployment-guide.md) for full instructions.

## Developer Onboarding

1. Read [docs/architecture.md](docs/architecture.md)
2. Read [docs/database-schema.md](docs/database-schema.md)
3. Explore `backend/app/` and `frontend/src/` README files in each folder
4. Review [docs/roadmap.md](docs/roadmap.md)

## License

Proprietary – KrishiNect Platform (placeholder).
