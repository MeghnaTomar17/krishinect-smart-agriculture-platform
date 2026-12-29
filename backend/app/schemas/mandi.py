"""Mandi price query and response DTOs."""

import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal

from pydantic import BaseModel, Field, computed_field, field_validator

from app.schemas.crop import CropCategoryRead


class MandiRecordProvenance(BaseModel):
    source: str | None = None
    import_run_id: uuid.UUID | None = None
    price_date: date

    @computed_field
    @property
    def is_stale(self) -> bool:
        return self.price_date < date.today() - timedelta(days=7)


class MandiPriceRead(MandiRecordProvenance):
    id: uuid.UUID
    crop_id: uuid.UUID
    state: str
    district: str | None
    mandi_name: str | None
    price_min: Decimal
    price_max: Decimal
    price_modal: Decimal
    price_date: date
    market_id: uuid.UUID | None = None
    variety: str | None = None
    unit: str | None = None
    source: str | None = None
    crop: CropCategoryRead | None = None

    model_config = {"from_attributes": True}

    @field_validator("variety")
    @classmethod
    def blank_variety_is_unknown(cls, value: str | None) -> str | None:
        return value or None


class MandiFilterOptions(BaseModel):
    states: list[str]
    districts: list[str]
    crops: list[CropCategoryRead]


class MandiTrendPoint(BaseModel):
    price_date: date
    price_modal: Decimal
    price_min: Decimal
    price_max: Decimal


class MandiSeries(BaseModel):
    """The single market, variety, unit and source a trend is drawn from."""

    market_id: uuid.UUID | None = None
    mandi_name: str | None
    variety: str | None
    unit: str | None
    source: str | None


class MandiTrendRead(BaseModel):
    crop_id: uuid.UUID
    state: str
    district: str | None
    points: list[MandiTrendPoint]
    series: MandiSeries | None = None
    series_count: int = 0


class MandiDashboardCard(MandiRecordProvenance):
    crop_name: str
    crop_slug: str
    state: str
    district: str | None
    latest_modal: Decimal
    previous_modal: Decimal | None
    change_percent: float | None
    price_date: date
    market_id: uuid.UUID | None = None
    variety: str | None = None
    mandi_name: str | None = None
    unit: str | None = None
    source: str | None = None


class MandiNearbyMarket(BaseModel):
    id: uuid.UUID
    name: str
    state: str
    district: str | None
    latitude: float
    longitude: float
    location_source: str | None
    distance_km: float
    latest_prices: list[MandiPriceRead]


class MandiSyncStatus(BaseModel):
    provider: str = "ogd"
    enabled: bool
    can_attempt: bool
    status: str
    last_attempt_at: datetime | None = None
    last_success_at: datetime | None = None
    failure_message: str | None = None
    next_attempt_at: datetime | None = None
    schedule: str = "20:00 Asia/Kolkata"


class MandiSourceStatus(BaseModel):
    source: str
    licence: str
    reference: str | None
    last_imported_at: datetime
    last_successful_import_at: datetime | None = None
    latest_observation: date | None
    rejected_count: int
    is_stale: bool
    synchronization: MandiSyncStatus | None = None
