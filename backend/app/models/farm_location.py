"""Field ORM model. The table keeps its original name, ``farm_locations``."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from geoalchemy2 import Geometry
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.farmer import Farmer


class FarmLocation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "farm_locations"
    __table_args__ = (
        # The database rejects a field that points at another farmer's farm.
        ForeignKeyConstraint(["farm_id", "farmer_id"], ["farms.id", "farms.farmer_id"], name="fk_farm_locations_farm_owner"),
        CheckConstraint("area_sq_m IS NULL OR area_sq_m >= 0", name="ck_farm_locations_area_sq_m_nonnegative"),
        Index("ix_farm_locations_active_farmer", "farmer_id", postgresql_where=text("archived_at IS NULL")),
    )

    farmer_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("farmers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    farm_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    geometry: Mapped[Any] = mapped_column(
        Geometry(geometry_type="GEOMETRY", srid=4326),
        nullable=False,
    )
    area_hectares: Mapped[float | None] = mapped_column(Float, nullable=True)
    area_sq_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    farmer: Mapped[Farmer] = relationship(back_populates="farm_locations")
