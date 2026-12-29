"""Crop category ORM model."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String, false
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.crop_listing import CropListing
    from app.models.mandi_price import MandiPrice


class CropCategory(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "crop_categories"

    name: Mapped[str] = mapped_column(String(128), nullable=False)
    slug: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    # Official market commodities need not be cultivable crops or listing categories.
    mandi_only: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=false())
    parent_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("crop_categories.id", ondelete="SET NULL"),
        nullable=True,
    )

    parent: Mapped[CropCategory | None] = relationship(
        remote_side="CropCategory.id",
        back_populates="children",
    )
    children: Mapped[list[CropCategory]] = relationship(back_populates="parent")
    crop_listings: Mapped[list[CropListing]] = relationship(back_populates="category")
    mandi_prices: Mapped[list[MandiPrice]] = relationship(back_populates="crop")
