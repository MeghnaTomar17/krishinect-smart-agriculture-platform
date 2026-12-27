"""Immutable record of a successful prediction. Reading it never runs a model."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import CheckConstraint, Float, ForeignKey, ForeignKeyConstraint, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin


class PredictionRecord(Base, UUIDPrimaryKeyMixin, CreatedAtMixin):
    __tablename__ = "prediction_records"
    __table_args__ = (
        ForeignKeyConstraint(
            ["crop_cycle_id", "field_id"],
            ["field_crop_cycles.id", "field_crop_cycles.field_id"],
            name="fk_prediction_records_cycle",
        ),
        CheckConstraint("module_id IN ('M01', 'M02', 'M03', 'M04', 'M05')", name="ck_prediction_records_module"),
        CheckConstraint("crop_cycle_id IS NULL OR field_id IS NOT NULL", name="ck_prediction_records_cycle_field"),
        Index("ix_prediction_records_farmer_created", "farmer_id", "created_at"),
        Index("ix_prediction_records_field_created", "field_id", "created_at"),
    )

    farmer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False
    )
    field_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("farm_locations.id", ondelete="CASCADE"), nullable=True
    )
    crop_cycle_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    module_id: Mapped[str] = mapped_column(String(3), nullable=False)
    prediction_type: Mapped[str] = mapped_column(String(64), nullable=False)
    model_version: Mapped[str] = mapped_column(String(128), nullable=False)
    artifact_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    input_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    result: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    explanation: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    limitation: Mapped[str] = mapped_column(Text, nullable=False)
    media_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
