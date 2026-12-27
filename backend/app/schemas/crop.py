"""Marketplace listing and category DTOs."""

import uuid
from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field, ValidationInfo, field_validator, model_validator

from app.core.constants import ListingStatus


class ListingSortField(str, Enum):
    CREATED_AT = "created_at"
    PRICE = "price_per_unit"
    TITLE = "title"
    DISTANCE = "distance"


class SortOrder(str, Enum):
    ASC = "asc"
    DESC = "desc"


class CropCategoryRead(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    parent_id: uuid.UUID | None = None

    model_config = {"from_attributes": True}


class CropListingCreate(BaseModel):
    category_id: uuid.UUID
    title: str = Field(min_length=3, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    price_per_unit: Decimal = Field(gt=0, max_digits=12, decimal_places=2, allow_inf_nan=False)
    quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=2, allow_inf_nan=False)
    unit: str = Field(min_length=1, max_length=32)
    status: ListingStatus = ListingStatus.DRAFT
    image_url: str | None = Field(default=None, max_length=512)
    public_latitude: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    public_longitude: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)
    public_locality: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def location_is_a_pair(self):
        if (self.public_latitude is None) != (self.public_longitude is None):
            raise ValueError("public_latitude and public_longitude go together")
        return self

    @field_validator("title", "unit")
    @classmethod
    def strip_required_text(cls, value: str, info: ValidationInfo) -> str:
        value = value.strip()
        min_length = 3 if info.field_name == "title" else 1
        if len(value) < min_length:
            raise ValueError(f"{info.field_name} must contain at least {min_length} characters")
        return value

    @field_validator("image_url")
    @classmethod
    def validate_listing_image_path(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if (
            not value.startswith("/uploads/listings/")
            or ".." in value.split("/")
            or any(character in value for character in ("\\", "?", "#"))
        ):
            raise ValueError("Image must reference an uploaded listing image")
        return value


class CropListingUpdate(BaseModel):
    category_id: uuid.UUID | None = None
    title: str | None = Field(default=None, min_length=3, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    price_per_unit: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2, allow_inf_nan=False)
    quantity: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2, allow_inf_nan=False)
    unit: str | None = Field(default=None, min_length=1, max_length=32)
    status: ListingStatus | None = None
    image_url: str | None = Field(default=None, max_length=512)
    public_latitude: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    public_longitude: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)
    public_locality: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def location_is_a_pair(self):
        if (self.public_latitude is None) != (self.public_longitude is None):
            raise ValueError("public_latitude and public_longitude go together")
        return self

    @field_validator("title", "unit")
    @classmethod
    def strip_optional_text(cls, value: str | None, info: ValidationInfo) -> str | None:
        if value is None:
            return value
        value = value.strip()
        min_length = 3 if info.field_name == "title" else 1
        if len(value) < min_length:
            raise ValueError(f"{info.field_name} must contain at least {min_length} characters")
        return value

    @field_validator("image_url")
    @classmethod
    def validate_listing_image_path(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if (
            not value.startswith("/uploads/listings/")
            or ".." in value.split("/")
            or any(character in value for character in ("\\", "?", "#"))
        ):
            raise ValueError("Image must reference an uploaded listing image")
        return value

    @model_validator(mode="after")
    def reject_null_required_fields(self) -> "CropListingUpdate":
        required_fields = {"category_id", "title", "price_per_unit", "quantity", "unit", "status"}
        for field_name in required_fields & self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")
        return self


class CropListingStatusUpdate(BaseModel):
    status: ListingStatus


class FarmerSummary(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    display_name: str
    state: str | None
    district: str | None

    model_config = {"from_attributes": True}


class CropListingRead(BaseModel):
    id: uuid.UUID
    farmer_id: uuid.UUID
    category_id: uuid.UUID
    title: str
    description: str | None
    price_per_unit: Decimal
    quantity: Decimal
    unit: str
    status: ListingStatus
    image_url: str | None
    created_at: datetime
    updated_at: datetime
    public_latitude: float | None = None
    public_longitude: float | None = None
    public_locality: str | None = None
    hidden_reason: str | None = None
    distance_km: float | None = None
    category: CropCategoryRead | None = None
    farmer: FarmerSummary | None = None

    model_config = {"from_attributes": True}


class ListingUnitAnalytics(BaseModel):
    unit: str
    total_quantity: Decimal
    average_price: Decimal


class ListingAnalyticsRead(BaseModel):
    total_listings: int
    active_listings: int
    draft_listings: int
    sold_listings: int
    total_quantity_listed: Decimal | None
    average_price: Decimal | None
    by_unit: list[ListingUnitAnalytics] = Field(default_factory=list)


class ImageUploadResponse(BaseModel):
    image_url: str
