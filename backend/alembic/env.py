"""
KrishiNect - alembic/env.py

Purpose:
    Alembic migration runtime

Responsibilities:
    Run migrations against PostGIS DB

Future Dependencies:
    database.base, models

TODOs:
    - Configure target_metadata
    - Use async or sync engine from settings

# TODO: from alembic import context
# TODO: from app.database.base import Base
# TODO: target_metadata = Base.metadata

def run_migrations_offline() -> None:
    raise NotImplementedError("Configure Alembic env.py")

def run_migrations_online() -> None:
    raise NotImplementedError("Configure Alembic env.py")
