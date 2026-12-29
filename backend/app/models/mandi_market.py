"""Mandi markets and traceable price import runs."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from geoalchemy2 import Geometry
from sqlalchemy import Date, DateTime, Integer, String, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin


class MandiMarket(Base, UUIDPrimaryKeyMixin, CreatedAtMixin):
    __tablename__ = "mandi_markets"
    __table_args__ = (UniqueConstraint("source", "source_market_key", name="uq_mandi_markets_source_key"),)

    source: Mapped[str] = mapped_column(String(64), nullable=False)
    source_market_key: Mapped[str] = mapped_column(String(128), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    state: Mapped[str] = mapped_column(String(128), nullable=False)
    district: Mapped[str | None] = mapped_column(String(128), nullable=True)
    # Null when no independently sourced coordinate exists; distance is then unavailable.
    location: Mapped[Any | None] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=False), nullable=True
    )
    location_source: Mapped[str | None] = mapped_column(String(255), nullable=True)


class MandiImportRun(Base, UUIDPrimaryKeyMixin, CreatedAtMixin):
    __tablename__ = "mandi_import_runs"

    source: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    licence: Mapped[str] = mapped_column(String(255), nullable=False)
    reference: Mapped[str | None] = mapped_column(String(512), nullable=True)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    inserted_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    updated_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    unchanged_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    rejected_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    rejections: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    added_commodities: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    latest_observation: Mapped[date | None] = mapped_column(Date, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
