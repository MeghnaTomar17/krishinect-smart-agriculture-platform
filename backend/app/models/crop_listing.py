"""Crop listing ORM model."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from geoalchemy2 import Geometry
from geoalchemy2.shape import to_shape
from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Index, Numeric, String, Text, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import ListingStatus
from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.crop_category import CropCategory
    from app.models.farmer import Farmer
    from app.models.message import Message


class CropListing(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "crop_listings"
    __table_args__ = (
        CheckConstraint("price_per_unit > 0", name="ck_crop_listings_price_positive"),
        CheckConstraint("quantity > 0", name="ck_crop_listings_quantity_positive"),
        Index(
            "ix_crop_listings_title_search",
            text("to_tsvector('english', coalesce(title, '') || ' ' || coalesce(description, ''))"),
            postgresql_using="gin",
        ),
    )

    farmer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("farmers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("crop_categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    price_per_unit: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    image_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    status: Mapped[ListingStatus] = mapped_column(
        Enum(
            ListingStatus,
            name="listing_status",
            native_enum=True,
            values_callable=lambda enum: [e.value for e in enum],
        ),
        nullable=False,
        server_default=ListingStatus.DRAFT.value,
        index=True,
    )

    # A coarse point the farmer chose to publish. It is never derived from a field boundary.
    public_point: Mapped[Any | None] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=False), nullable=True
    )
    public_locality: Mapped[str | None] = mapped_column(String(255), nullable=True)
    hidden_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    hidden_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)

    farmer: Mapped[Farmer] = relationship(back_populates="crop_listings")
    category: Mapped[CropCategory] = relationship(back_populates="crop_listings")
    messages: Mapped[list[Message]] = relationship(back_populates="listing")

    @property
    def public_latitude(self) -> float | None:
        return None if self.public_point is None else to_shape(self.public_point).y

    @property
    def public_longitude(self) -> float | None:
        return None if self.public_point is None else to_shape(self.public_point).x
