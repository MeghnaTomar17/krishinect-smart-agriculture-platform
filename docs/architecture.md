# KrishiNect system architecture

The root [roadmap.md](../roadmap.md) is the authoritative architecture and delivery standard. This document describes the current implementation and identifies target boundaries that are not yet complete.

## Current runtime

```mermaid
flowchart TB
    Browser[React + TypeScript SPA]
    API[FastAPI modular monolith]
    Routers[HTTP routers and Pydantic schemas]
    Services[Application/service classes]
    ORM[SQLAlchemy models]
    DB[(PostgreSQL + PostGIS)]
    Crop[Crop Recommendation service]
    Fert[Fertilizer Recommendation service]
    Browser --> API
    API --> Routers
    Routers --> Services
    Services --> ORM
    ORM --> DB
    Services -->|HTTP adapters| Crop
    Services -->|HTTP adapters| Fert
```

The core platform is a modular monolith. Crop and Fertilizer Recommendation remain separate inference services. Their models, artifacts, datasets, notebooks, and evaluation are owner-maintained; no additional ML capability is implied by this diagram.

## Backend layers

| Layer | Location | Current responsibility |
|---|---|---|
| Routers | backend/app/routers/ | HTTP contracts, request dependencies and authorization |
| Schemas | backend/app/schemas/ | Pydantic request/response DTOs |
| Services | backend/app/services/ | Business orchestration and SQLAlchemy queries |
| Models | backend/app/models/ | ORM persistence mapping |
| Core | backend/app/core/ | Configuration, JWT, dependencies, safe API errors |
| Database | backend/app/database/ and backend/alembic/ | Async sessions, seed commands, explicit migrations |

The target roadmap specifies a repository/persistence boundary. Current services query SQLAlchemy models directly, so that boundary is not yet implemented.

## Frontend layers

The SPA uses route-level pages, layouts, components, hooks, feature services, shared Axios API integration, auth context, and TypeScript DTOs under frontend/src/. The current UI is an early MVP rather than the final design system.

## Database and startup

PostgreSQL/PostGIS is the persistence target; SQLAlchemy and Alembic define the schema. Migrations are explicit operations and are not run by API startup. Demonstration mandi prices are opt-in development data and are not live market information.

## Planned boundaries

Weather has a non-ML provider-gated application slice, farmer analytics aggregate existing listing/farm data, and farm GIS uses PostGIS geometry with Shapely validation. Farm crop-cycle/soil/activity history, orders, full notification lifecycle, admin workflows, Knowledge Hub/RAG, and additional intelligence features remain incomplete. New standalone services should not be introduced for core business modules without a demonstrated need. Existing ML services remain isolated behind HTTP adapters.

## Related documents

- [Database schema](database-schema.md)
- [Current API reference](api-documentation.md)
- [GIS module](gis-module.md)
- [Planned AI modules](future-ai-modules.md)
- [Deployment guide](deployment-guide.md)

## Current regional model boundary

M04 historical regional yield and M05 single-site measured-moisture persistence each have bounded internal service clients and farmer-only API routes; service URLs are pinned to loopback for local guarded acceptance. Both reuse private field prediction history, no DB migration. M04 support selector exposes only the qualified historical combinations. M05 requires scope attestation and validates exact deterministic output; no trained-model or irrigation prescription claim. M03 gateway and optional field-geotag history retained. M06 remains independent/pending qualification. See `engineering/OVERNIGHT_EXECUTION_REPORT.md` for evidence and open release requirements.
