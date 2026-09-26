"""Run Alembic migrations programmatically."""

from alembic import command
from alembic.config import Config


def run_migrations() -> None:
    config = Config("alembic.ini")
    command.upgrade(config, "head")
