# Backend

## Purpose

Hosts the KrishiNect REST API built with FastAPI, SQLAlchemy, Alembic, PostgreSQL, and PostGIS.

## Contains

- `app/` – Application package (core, database, models, schemas, services, routers, middleware, utils, ai_modules)
- `tests/` – Pytest API integration suite
- `security_tests/` – database-independent security and schema contract tests
- `alembic/` – Database migrations
- `requirements.txt`, `Dockerfile`, `.env.example`, `alembic.ini`, `pytest.ini`

## Responsibilities

- HTTP API surface for auth, users, farmers, buyers, crops, mandi, maps, messages, notifications
- Persistence layer and geospatial data
- JWT authentication and farmer/buyer role checks

Database migrations are explicit operations (`alembic upgrade head` from `backend/`). Application startup does not migrate the schema or insert demonstration market data. Copy `.env.example` to `.env` and generate a unique `JWT_SECRET_KEY` of at least 32 characters before starting the API. See `docs/deployment-guide.md` for local seed commands and production configuration requirements.

Backend integration tests require `TEST_DATABASE_URL` (an isolated disposable database whose name contains `test`), `APP_ENV=test`, and `KRISHINECT_ALLOW_TEST_DB_MUTATION=1`. Without all three, the integration suite skips before migrations run. Each test rolls back its app writes through an outer transaction/savepoint fixture; Alembic upgrades persist in the disposable test DB. Never point this variable at a development or production database.

## Future Expansion

- gRPC or event bus for `ml-services/`
- Caching (Redis), object storage (S3), background workers (Celery)
- Rate limiting, API versioning, OpenTelemetry
