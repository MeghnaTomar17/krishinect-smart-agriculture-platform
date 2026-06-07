# Alembic Versions

## Purpose

Stores incremental database migration revision files.

## Contains

- `*.py` migration scripts (created in Phase 1 implementation)
- `.gitkeep` until first migration exists

## Responsibilities

- Versioned DDL for PostgreSQL/PostGIS schema

## Future Expansion

- Squashed baseline migration for greenfield deploys
- Data backfill migrations in separate revisions
