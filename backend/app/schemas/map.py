"""GIS and GeoJSON DTOs for farm locations."""

import uuid
import math
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.utils.geo_utils import MAX_GEOMETRY_POSITIONS, _positions, validate_geojson_geometry


class GeoJSONGeometry(BaseModel):
    type: Literal["Point", "Polygon", "MultiPolygon"]
    coordinates: Any

    @model_validator(mode="after")
    def validate_supported_geometry(self) -> "GeoJSONGeometry":
        validate_geojson_geometry({"type": self.type, "coordinates": self.coordinates})
        return self


class GeoJSONFeature(BaseModel):
    type: Literal["Feature"]
    geometry: GeoJSONGeometry
    properties: dict[str, Any] = Field(default_factory=dict)


class FarmLocationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    geojson: GeoJSONFeature
    area_hectares: float | None = Field(default=None, ge=0)

    @field_validator("name")
    @classmethod
    def trim_name(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def boundary_area_is_derived(self) -> "FarmLocationCreate":
        if self.geojson.geometry.type != "Point" and self.area_hectares is not None:
            raise ValueError("Area is calculated from polygon boundaries; omit area_hectares")
        if self.area_hectares is not None and not math.isfinite(self.area_hectares):
            raise ValueError("Point area must be a finite number")
        if not self.name:
            raise ValueError("Farm name cannot be blank")
        return self


class FarmLocationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    geojson: GeoJSONFeature | None = None
    area_hectares: float | None = Field(default=None, ge=0)

    @field_validator("name")
    @classmethod
    def trim_name(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @model_validator(mode="after")
    def boundary_area_is_derived(self) -> "FarmLocationUpdate":
        if self.geojson is not None and self.geojson.geometry.type != "Point" and self.area_hectares is not None:
            raise ValueError("Area is calculated from polygon boundaries; omit area_hectares")
        if self.name == "":
            raise ValueError("Farm name cannot be blank")
        if self.area_hectares is not None and not math.isfinite(self.area_hectares):
            raise ValueError("Point area must be a finite number")
        return self


class FarmLocationProperties(BaseModel):
    id: uuid.UUID
    name: str
    area_hectares: float | None
    created_at: datetime


class GeoJSONFeatureCollection(BaseModel):
    type: str = "FeatureCollection"
    features: list[dict[str, Any]]


class FarmLocationPage(BaseModel):
    type: str = "FeatureCollection"
    features: list[dict[str, Any]]
    page: int
    page_size: int
    total: int
    pages: int


class FarmGeoJSONImport(BaseModel):
    type: Literal["FeatureCollection"]
    features: list[GeoJSONFeature] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def validate_total_import_size(self) -> "FarmGeoJSONImport":
        count = 0
        for feature in self.features:
            for _ in _positions(feature.geometry.coordinates, {"Point": 0, "Polygon": 2, "MultiPolygon": 3}[feature.geometry.type]):
                count += 1
                if count > 100_000:
                    raise ValueError("Imported collection exceeds 100,000 total positions")
        return self
