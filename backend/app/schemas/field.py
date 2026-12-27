"""Farm and field DTOs. Coordinates are GeoJSON [longitude, latitude] in WGS84."""

import math
import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.map import GeoJSONGeometry


class StrictModel(BaseModel):
    """Reject unknown keys, so a client can never supply an owner id."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def _require_point(value: GeoJSONGeometry | None) -> GeoJSONGeometry | None:
    if value is not None and value.type != "Point":
        raise ValueError("Farm location must be a Point")
    return value


class FarmCreate(StrictModel):
    name: str = Field(min_length=1, max_length=255)
    locality: str | None = Field(default=None, max_length=255)
    location: GeoJSONGeometry | None = None

    _point_only = field_validator("location")(_require_point)


class FarmUpdate(StrictModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    locality: str | None = Field(default=None, max_length=255)
    location: GeoJSONGeometry | None = None

    _point_only = field_validator("location")(_require_point)

    @model_validator(mode="after")
    def name_cannot_be_cleared(self) -> "FarmUpdate":
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Farm name cannot be cleared")
        return self


class FarmRead(BaseModel):
    id: uuid.UUID
    name: str
    locality: str | None
    location: dict[str, Any] | None
    field_count: int
    created_at: datetime
    updated_at: datetime
    archived_at: datetime | None


def _check_point_area(value: float | None) -> float | None:
    if value is not None and not math.isfinite(value):
        raise ValueError("Point area must be a finite number")
    return value


class FieldCreate(StrictModel):
    name: str = Field(min_length=1, max_length=255)
    farm_id: uuid.UUID | None = None
    geometry: GeoJSONGeometry
    area_hectares: float | None = Field(default=None, ge=0)
    notes: str | None = Field(default=None, max_length=2000)

    _finite_area = field_validator("area_hectares")(_check_point_area)

    @model_validator(mode="after")
    def boundary_area_is_derived(self) -> "FieldCreate":
        if self.geometry.type != "Point" and self.area_hectares is not None:
            raise ValueError("Area is calculated from polygon boundaries; omit area_hectares")
        return self


class FieldUpdate(StrictModel):
    revision: int = Field(ge=1)
    name: str | None = Field(default=None, min_length=1, max_length=255)
    farm_id: uuid.UUID | None = None
    geometry: GeoJSONGeometry | None = None
    area_hectares: float | None = Field(default=None, ge=0)
    notes: str | None = Field(default=None, max_length=2000)

    _finite_area = field_validator("area_hectares")(_check_point_area)

    @model_validator(mode="after")
    def check_changes(self) -> "FieldUpdate":
        for name in ("name", "geometry"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be cleared")
        if self.geometry is not None and self.geometry.type != "Point" and self.area_hectares is not None:
            raise ValueError("Area is calculated from polygon boundaries; omit area_hectares")
        return self


class FieldRead(BaseModel):
    id: uuid.UUID
    farm_id: uuid.UUID | None
    name: str
    notes: str | None
    geometry: dict[str, Any]
    area_sq_m: float | None
    area_hectares: float | None
    area_source: Literal["boundary", "manual"] | None
    revision: int
    created_at: datetime
    updated_at: datetime
    archived_at: datetime | None


class FieldRevisionRead(BaseModel):
    revision: int
    geometry: dict[str, Any]
    area_sq_m: float | None
    created_at: datetime
