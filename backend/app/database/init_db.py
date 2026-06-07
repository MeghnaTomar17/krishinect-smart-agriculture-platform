"""
KrishiNect - database/init_db.py

Purpose:
    Database initialization helpers for development and first deploy.

Responsibilities:
    - Create extensions (PostGIS)
    - Seed reference data (crop categories) when implemented

Future Dependencies:
    - Alembic migrations (preferred for schema)
    - CLI or startup hook in main.py

TODOs:
    - Run CREATE EXTENSION IF NOT EXISTS postgis
    - Optional seed script idempotency
"""

async def init_extensions() -> None:
    """Enable PostGIS and other DB extensions. TODO: implement."""
    pass


async def seed_reference_data() -> None:
    """Insert default crop categories etc. TODO: implement."""
    pass
