"""Mandi price ORM model."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.crop_category import CropCategory


class MandiPrice(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "mandi_prices"

    crop_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("crop_categories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    state: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    mandi_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    price_min: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    price_max: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    price_modal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    price_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)

    crop: Mapped[CropCategory] = relationship(back_populates="mandi_prices")
