# Alembic Versions

## Purpose

Stores incremental database migration revision files.

## Contains

- 001_initial.py — initial PostgreSQL/PostGIS schema
- 002_marketplace_mandi.py — listing image and mandi district fields
- 003_domain_integrity_constraints.py — ORM enum alignment and core price/quantity checks

## Responsibilities

- Versioned DDL for PostgreSQL/PostGIS schema

## Migration policy

Do not rewrite revisions that may have been applied. Add forward revisions and validate upgrades/downgrades against a disposable PostgreSQL/PostGIS database. Application startup does not apply migrations.

## Future Expansion

- Squashed baseline migration for greenfield deploys
- Data backfill migrations in separate revisions
