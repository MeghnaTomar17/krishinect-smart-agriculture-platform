"""Farmer-recorded field history. Soil and activity rows are voided, never edited."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin

CROP_CYCLE_STATUSES = ("planned", "active", "harvested", "closed")
HARVEST_UNITS = ("kg", "quintal", "tonne")
SOIL_SOURCES = ("lab_report", "soil_health_card", "test_kit", "other")
SOIL_PARAMETERS = ("N", "P", "K", "OC", "EC")
SOIL_UNITS = ("kg_per_ha", "mg_per_kg", "percent", "ds_per_m")
ACTIVITY_TYPES = ("sowing", "irrigation", "fertilization", "pest_control", "weeding", "harvest", "other")


def _one_of(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(value) for value in values)})"


def _field_fk() -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), ForeignKey("farm_locations.id", ondelete="CASCADE"), nullable=False)


def _cycle_of_same_field(name: str) -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        ["crop_cycle_id", "field_id"], ["field_crop_cycles.id", "field_crop_cycles.field_id"], name=name
    )


class FieldCropCycle(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "field_crop_cycles"
    __table_args__ = (
        UniqueConstraint("id", "field_id", name="uq_field_crop_cycles_id_field"),
        CheckConstraint(_one_of("status", CROP_CYCLE_STATUSES), name="ck_field_crop_cycles_status"),
        CheckConstraint(
            "(harvest_quantity IS NULL) = (harvest_unit IS NULL)", name="ck_field_crop_cycles_harvest_pair"
        ),
        Index("ix_field_crop_cycles_field_id", "field_id"),
    )

    field_id: Mapped[uuid.UUID] = _field_fk()
    crop_name: Mapped[str] = mapped_column(String(128), nullable=False)
    crop_category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("crop_categories.id", ondelete="RESTRICT"), nullable=True
    )
    variety_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    season_label: Mapped[str | None] = mapped_column(String(64), nullable=True)
    sowing_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expected_harvest_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    actual_harvest_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    harvest_quantity: Mapped[float | None] = mapped_column(Float, nullable=True)
    harvest_unit: Mapped[str | None] = mapped_column(String(16), nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class FieldSoilObservation(Base, UUIDPrimaryKeyMixin, CreatedAtMixin):
    __tablename__ = "field_soil_observations"
    __table_args__ = (
        _cycle_of_same_field("fk_field_soil_observations_cycle"),
        CheckConstraint(_one_of("source", SOIL_SOURCES), name="ck_field_soil_observations_source"),
        CheckConstraint("ph IS NULL OR (ph >= 0 AND ph <= 14)", name="ck_field_soil_observations_ph"),
        Index("ix_field_soil_observations_field_id", "field_id"),
    )

    field_id: Mapped[uuid.UUID] = _field_fk()
    crop_cycle_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    observed_on: Mapped[date] = mapped_column(Date, nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    ph: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    void_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)

    measurements: Mapped[list[FieldSoilMeasurement]] = relationship(
        lazy="selectin", cascade="all, delete-orphan", order_by="FieldSoilMeasurement.parameter_code"
    )


class FieldSoilMeasurement(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "field_soil_measurements"
    __table_args__ = (
        UniqueConstraint("observation_id", "parameter_code", name="uq_field_soil_measurements_parameter"),
        CheckConstraint(_one_of("parameter_code", SOIL_PARAMETERS), name="ck_field_soil_measurements_parameter"),
        CheckConstraint(_one_of("unit_code", SOIL_UNITS), name="ck_field_soil_measurements_unit"),
        CheckConstraint("value >= 0", name="ck_field_soil_measurements_value"),
    )

    observation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("field_soil_observations.id", ondelete="CASCADE"), nullable=False
    )
    parameter_code: Mapped[str] = mapped_column(String(8), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit_code: Mapped[str] = mapped_column(String(16), nullable=False)
    method: Mapped[str | None] = mapped_column(String(128), nullable=True)


class FieldActivity(Base, UUIDPrimaryKeyMixin, CreatedAtMixin):
    __tablename__ = "field_activities"
    __table_args__ = (
        _cycle_of_same_field("fk_field_activities_cycle"),
        CheckConstraint(_one_of("activity_type", ACTIVITY_TYPES), name="ck_field_activities_type"),
        Index("ix_field_activities_field_occurred", "field_id", "occurred_at"),
    )

    field_id: Mapped[uuid.UUID] = _field_fk()
    crop_cycle_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    activity_type: Mapped[str] = mapped_column(String(32), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    void_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
