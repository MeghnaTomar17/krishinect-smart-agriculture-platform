# Infrastructure

## Purpose

Container orchestration and environment configuration for local and cloud deployment.

## Contains

- `docker-compose.yml` – Local development stack (API, frontend, PostgreSQL/PostGIS, fertilizer inference)
- Environment templates and deployment notes (see `docs/deployment-guide.md`)

## Responsibilities

- Reproducible local service networking and persistent development database volume
- API configuration through the local backend/.env file
- Explicit database migration before API use; startup does not run migrations

## Future Expansion

- AWS ECS/EKS, Terraform, CI/CD pipelines, secrets management, production health/backup/monitoring
