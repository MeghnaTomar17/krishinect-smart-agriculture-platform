# Infrastructure

## Purpose

Container orchestration and environment configuration for local and cloud deployment.

## Contains

- `docker-compose.yml` – Multi-service stack (API, frontend, PostgreSQL/PostGIS)
- Environment templates and deployment notes (see `docs/deployment-guide.md`)

## Responsibilities

- Consistent dev/prod parity via Docker
- Service networking, volumes, health checks (to be refined in Phase 1 implementation)

## Future Expansion

- AWS ECS/EKS, Terraform, CI/CD pipelines, secrets management
