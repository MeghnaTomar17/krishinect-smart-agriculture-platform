"""
KrishiNect - database/base.py

Purpose:
    Declarative base and mixins shared by all ORM models.

Responsibilities:
    - Base metadata for Alembic autogenerate
    - Common columns: id, created_at, updated_at

Future Dependencies:
    - All models in app/models/
    - alembic/env.py

TODOs:
    - Add UUID primary keys and soft-delete mixin if required
"""

from datetime import datetime
from typing import Any

# TODO: from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
# TODO: from sqlalchemy import DateTime, func


class Base:
    """Placeholder declarative base. TODO: replace with DeclarativeBase."""

    metadata: Any = None  # type: ignore


class TimestampMixin:
    """Mixin for audit timestamps. TODO: map columns."""

    created_at: datetime
    updated_at: datetime
