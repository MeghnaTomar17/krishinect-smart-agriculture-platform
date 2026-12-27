"""Crop cycle, soil, activity and timeline DTOs."""

import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.field import StrictModel

CycleStatus = Literal["planned", "active", "harvested", "closed"]
HarvestUnit = Literal["kg", "quintal", "tonne"]
SoilSource = Literal["lab_report", "soil_health_card", "test_kit", "other"]
SoilParameter = Literal["N", "P", "K", "OC", "EC"]
SoilUnit = Literal["kg_per_ha", "mg_per_kg", "percent", "ds_per_m"]
ActivityType = Literal["sowing", "irrigation", "fertilization", "pest_control", "weeding", "harvest", "other"]


def _latest_recordable_date() -> date:
    # One day of slack covers farmers ahead of UTC.
    return datetime.now(timezone.utc).date() + timedelta(days=1)


class CropCycleCreate(StrictModel):
    crop_name: str = Field(min_length=1, max_length=128)
    crop_category_id: uuid.UUID | None = None
    variety_name: str | None = Field(default=None, max_length=128)
    season_label: str | None = Field(default=None, max_length=64)
    sowing_date: date | None = None
    expected_harvest_date: date | None = None
    status: Literal["planned", "active"] = "planned"
    notes: str | None = Field(default=None, max_length=2000)


class CropCycleUpdate(StrictModel):
    status: CycleStatus | None = None
    crop_name: str | None = Field(default=None, min_length=1, max_length=128)
    crop_category_id: uuid.UUID | None = None
    variety_name: str | None = Field(default=None, max_length=128)
    season_label: str | None = Field(default=None, max_length=64)
    sowing_date: date | None = None
    expected_harvest_date: date | None = None
    actual_harvest_date: date | None = None
    harvest_quantity: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    harvest_unit: HarvestUnit | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def required_values_cannot_be_cleared(self) -> "CropCycleUpdate":
        for name in ("status", "crop_name"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be cleared")
        return self


class CropCycleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    field_id: uuid.UUID
    crop_name: str
    crop_category_id: uuid.UUID | None
    variety_name: str | None
    season_label: str | None
    sowing_date: date | None
    expected_harvest_date: date | None
    actual_harvest_date: date | None
    harvest_quantity: float | None
    harvest_unit: str | None
    status: CycleStatus
    notes: str | None
    created_at: datetime
    updated_at: datetime


class SoilMeasurementInput(StrictModel):
    parameter_code: SoilParameter
    value: float = Field(ge=0, allow_inf_nan=False)
    unit_code: SoilUnit
    method: str | None = Field(default=None, max_length=128)


class SoilMeasurementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    parameter_code: str
    value: float
    unit_code: str
    method: str | None


class SoilObservationCreate(StrictModel):
    crop_cycle_id: uuid.UUID | None = None
    observed_on: date
    source: SoilSource
    ph: float | None = Field(default=None, ge=0, le=14, allow_inf_nan=False)
    notes: str | None = Field(default=None, max_length=2000)
    measurements: list[SoilMeasurementInput] = Field(default_factory=list, max_length=5)

    @field_validator("observed_on")
    @classmethod
    def not_in_future(cls, value: date) -> date:
        if value > _latest_recordable_date():
            raise ValueError("Observation date cannot be in the future")
        return value

    @model_validator(mode="after")
    def has_distinct_values(self) -> "SoilObservationCreate":
        codes = [item.parameter_code for item in self.measurements]
        if len(codes) != len(set(codes)):
            raise ValueError("Each soil parameter may appear once")
        if self.ph is None and not codes:
            raise ValueError("Record a pH or at least one measurement")
        return self


class SoilObservationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    field_id: uuid.UUID
    crop_cycle_id: uuid.UUID | None
    observed_on: date
    source: str
    ph: float | None
    notes: str | None
    measurements: list[SoilMeasurementRead]
    created_at: datetime
    voided_at: datetime | None
    void_reason: str | None


class ActivityCreate(StrictModel):
    crop_cycle_id: uuid.UUID | None = None
    activity_type: ActivityType
    occurred_at: AwareDatetime
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("occurred_at")
    @classmethod
    def not_in_future(cls, value: datetime) -> datetime:
        if value.date() > _latest_recordable_date():
            raise ValueError("Activity date cannot be in the future")
        return value


class ActivityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    field_id: uuid.UUID
    crop_cycle_id: uuid.UUID | None
    activity_type: str
    occurred_at: datetime
    notes: str | None
    created_at: datetime
    voided_at: datetime | None
    void_reason: str | None


class VoidRecord(StrictModel):
    reason: str = Field(min_length=1, max_length=500)


class TimelineItem(BaseModel):
    id: uuid.UUID
    kind: str
    occurred_at: datetime
    precision: Literal["date", "time"]
    voided: bool
    data: dict[str, Any]


class TimelinePage(BaseModel):
    items: list[TimelineItem]
    next_cursor: str | None
