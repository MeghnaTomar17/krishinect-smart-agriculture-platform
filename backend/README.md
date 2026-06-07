# Backend

## Purpose

Hosts the KrishiNect REST API built with FastAPI, SQLAlchemy, Alembic, PostgreSQL, and PostGIS.

## Contains

- `app/` – Application package (core, database, models, schemas, services, routers, middleware, utils, ai_modules)
- `tests/` – Pytest suite placeholders
- `alembic/` – Database migrations
- `requirements.txt`, `Dockerfile`, `.env.example`, `alembic.ini`, `pytest.ini`

## Responsibilities

- HTTP API surface for auth, users, farmers, buyers, crops, mandi, maps, messages, notifications
- Persistence layer and geospatial data
- JWT authentication and role-based access control (to be implemented in Phase 1)

## Future Expansion

- gRPC or event bus for `ml-services/`
- Caching (Redis), object storage (S3), background workers (Celery)
- Rate limiting, API versioning, OpenTelemetry
