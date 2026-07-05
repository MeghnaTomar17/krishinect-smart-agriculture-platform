"""Farm location ORM model with PostGIS geometry."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from geoalchemy2 import Geometry
from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.farmer import Farmer


class FarmLocation(Base, UUIDPrimaryKeyMixin, CreatedAtMixin):
    __tablename__ = "farm_locations"

    farmer_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("farmers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    geometry: Mapped[Any] = mapped_column(
        Geometry(geometry_type="GEOMETRY", srid=4326),
        nullable=False,
    )
    area_hectares: Mapped[float | None] = mapped_column(Float, nullable=True)

    farmer: Mapped[Farmer] = relationship(back_populates="farm_locations")
