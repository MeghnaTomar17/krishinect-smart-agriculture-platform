"""Farmer ORM model."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.crop_listing import CropListing
    from app.models.farm_location import FarmLocation
    from app.models.user import User


class Farmer(Base, UUIDPrimaryKeyMixin, CreatedAtMixin):
    __tablename__ = "farmers"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    district: Mapped[str | None] = mapped_column(String(128), nullable=True)
    state: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)

    user: Mapped[User] = relationship(back_populates="farmer")
    crop_listings: Mapped[list[CropListing]] = relationship(back_populates="farmer")
    farm_locations: Mapped[list[FarmLocation]] = relationship(back_populates="farmer")
