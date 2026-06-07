# KrishiNect System Architecture

## Vision

KrishiNect is a modular agricultural intelligence platform: one API and one SPA for Phase 1 MVP, with Phase 2 AI capabilities delivered as separate `ml-services` and thin adapters in `backend/app/ai_modules/`.

## High-Level Diagram

```mermaid
flowchart TB
    subgraph clients [Clients]
        Web[React SPA]
    end
    subgraph api [Backend API]
        Routers[FastAPI Routers]
        Services[Service Layer]
        ORM[SQLAlchemy Models]
    end
    subgraph data [Data]
        PG[(PostgreSQL + PostGIS)]
    end
    subgraph future [Phase 2 - Placeholders]
        ML[ml-services]
        AI[ai_modules clients]
    end
    Web --> Routers
    Routers --> Services
    Services --> ORM
    ORM --> PG
    Services -.-> AI
    AI -.-> ML
```

## Layered Backend Design

| Layer | Location | Responsibility |
|-------|----------|----------------|
| Routers | `backend/app/routers/` | HTTP, status codes, auth deps |
| Services | `backend/app/services/` | Business rules (Phase 1) |
| Schemas | `backend/app/schemas/` | Pydantic DTOs |
| Models | `backend/app/models/` | Persistence |
| Core | `backend/app/core/` | Config, JWT, DI, constants |

Routers stay thin; services orchestrate models and external calls.

## Frontend Architecture

- **Pages** – route-level screens
- **Components** – reusable UI by domain
- **Services** – Axios API layer
- **Context / Hooks** – auth and feature state
- **Routes** – `AppRoutes`, `ProtectedRoutes`

## Phase Boundaries

### Phase 1 (Implement here)

Authentication, dashboards, marketplace, mandi API, GIS storage, messaging, Docker.

### Phase 2 (Placeholders only)

Do not implement ML in Phase 1. Use `ai_modules/` and `ml-services/` documentation only.

## Cross-Cutting Concerns

- **Security**: JWT + RBAC (`farmer`, `buyer`, future `admin`)
- **GIS**: PostGIS geometries, GeoJSON at API boundary
- **Observability** (future): structured logs, metrics, tracing

## Scalability Path

1. Vertical scale API + DB
2. Read replicas for mandi/historical queries
3. Extract `ml-services` to independent deployables
4. Event bus for notifications and async inference

## Related Documents

- [database-schema.md](./database-schema.md)
- [api-documentation.md](./api-documentation.md)
- [gis-module.md](./gis-module.md)
- [future-ai-modules.md](./future-ai-modules.md)
- [deployment-guide.md](./deployment-guide.md)
- [roadmap.md](./roadmap.md)
