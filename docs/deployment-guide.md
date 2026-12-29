# KrishiNect Deployment Guide

## Prerequisites

- Docker & Docker Compose
- (Optional) Node 20+ and Python 3.11+ for local non-Docker dev

## Docker Compose (Recommended for Dev)

From repository root:

```powershell
cd infrastructure
docker compose up --build
```

| Service | Port | Description |
|---------|------|-------------|
| `db` | 5432 | PostgreSQL + PostGIS |
| `backend` | 8000 | FastAPI API |
| `frontend` | 80 | Nginx serving Vite build |

### Environment

1. Copy `backend/.env.example` → `backend/.env`.
2. Set `APP_ENV=development` for local use and generate a unique `JWT_SECRET_KEY` of at least 32 characters. Set explicit non-local origins and a managed secret for production (`APP_ENV=production`).
3. Copy `infrastructure/.env.example` → `infrastructure/.env` (optional).

### Database Migrations

Run migrations as an explicit operation before starting the API. API startup does not migrate the schema or seed sample prices.

```powershell
cd backend
alembic upgrade head
```

For local demo data, seed categories and optionally demonstration mandi records explicitly:

```powershell
python -m app.database.seed --categories
python -m app.database.seed --demo-mandi
```

Demonstration mandi values require an explicitly configured `APP_ENV=development`; do not use them as live market data. If the current local `.env` predates this setting, add it before running the demo seed command.

## Local Development (Without Docker)

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Requires local PostGIS instance matching `DATABASE_URL`.

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Set `VITE_API_URL=http://localhost:8000` in `frontend/.env`.

## Health Checks

- API: `GET http://localhost:8000/health`
- DB: `pg_isready` (configured in Compose)

## Production Considerations (Future)

- TLS termination at load balancer
- Secrets via AWS Secrets Manager / Parameter Store
- Managed RDS with PostGIS
- ECS/EKS for API and frontend
- S3 for static assets and ML artifacts
- CI/CD: test → build images → migrate → deploy

## AWS Placeholder

Target: ECS Fargate or EKS for services, RDS PostgreSQL with PostGIS, ALB, CloudFront for frontend. Document IaC in `infrastructure/` when added.

## Troubleshooting

| Issue | Action |
|-------|--------|
| DB connection refused | Wait for `db` healthcheck; verify `DATABASE_URL` host `db` vs `localhost` |
| PostGIS errors | Ensure `postgis/postgis` image and extension enabled |
| CORS errors | Add frontend origin to `CORS_ORIGINS` in backend `.env` |

## Current standalone integration/deployment boundary

The repository development composition remains incomplete for production. M01–M05 standalone services use loopback 8001–8005 locally; M03–M05 role-gated adapters are implemented pending current browser/DB acceptance. M06 lacks qualified final export/service. No Compose production rollout, cloud secret setup, public access, restore exercise, TLS, model artifact delivery or monitored deployment is approved. Use the guarded local owner-only startup and exact test commands in `engineering/OVERNIGHT_EXECUTION_REPORT.md`. Do not bind inference services publicly or use development/production DB for acceptance. Complete immutable version-pinned private artifact packaging, deployment-specific network/secret configuration, health/resource sizing, migration/backup/restore, threat/dependency and observability reviews before any G5 release.
