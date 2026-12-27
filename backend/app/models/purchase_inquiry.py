"""Buyer purchase inquiries and saved listings. An inquiry is interest, not a sale."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.buyer import Buyer
from app.models.crop_listing import CropListing

INQUIRY_STATUSES = ("pending", "responded", "declined", "withdrawn", "closed")


class PurchaseInquiry(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "purchase_inquiries"
    __table_args__ = (
        UniqueConstraint("buyer_id", "idempotency_key", name="uq_purchase_inquiries_buyer_key"),
        CheckConstraint(
            "status IN ('pending', 'responded', 'declined', 'withdrawn', 'closed')",
            name="ck_purchase_inquiries_status",
        ),
        CheckConstraint("quantity > 0", name="ck_purchase_inquiries_quantity"),
        CheckConstraint("proposed_price IS NULL OR proposed_price > 0", name="ck_purchase_inquiries_price"),
        Index("ix_purchase_inquiries_listing_id", "listing_id"),
        Index("ix_purchase_inquiries_buyer_created", "buyer_id", "created_at"),
    )

    listing_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("crop_listings.id", ondelete="CASCADE"), nullable=False
    )
    buyer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("buyers.id", ondelete="CASCADE"), nullable=False
    )
    idempotency_key: Mapped[str] = mapped_column(String(64), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    proposed_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    # The listing's asking price when the inquiry was made.
    asking_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    pickup_timeframe: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    farmer_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    listing: Mapped[CropListing] = relationship()
    buyer: Mapped[Buyer] = relationship()


class Favorite(Base, UUIDPrimaryKeyMixin, CreatedAtMixin):
    __tablename__ = "favorites"
    __table_args__ = (UniqueConstraint("buyer_id", "listing_id", name="uq_favorites_buyer_listing"),)

    buyer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("buyers.id", ondelete="CASCADE"), nullable=False
    )
    listing_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("crop_listings.id", ondelete="CASCADE"), nullable=False
    )
