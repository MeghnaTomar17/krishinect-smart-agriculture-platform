"""Mandi price query and response DTOs."""

import uuid
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.crop import CropCategoryRead


class MandiPriceRead(BaseModel):
    id: uuid.UUID
    crop_id: uuid.UUID
    state: str
    district: str | None
    mandi_name: str | None
    price_min: Decimal
    price_max: Decimal
    price_modal: Decimal
    price_date: date
    crop: CropCategoryRead | None = None

    model_config = {"from_attributes": True}


class MandiFilterOptions(BaseModel):
    states: list[str]
    districts: list[str]
    crops: list[CropCategoryRead]


class MandiTrendPoint(BaseModel):
    price_date: date
    price_modal: Decimal
    price_min: Decimal
    price_max: Decimal


class MandiTrendRead(BaseModel):
    crop_id: uuid.UUID
    state: str
    district: str | None
    points: list[MandiTrendPoint]


class MandiDashboardCard(BaseModel):
    crop_name: str
    crop_slug: str
    state: str
    district: str | None
    latest_modal: Decimal
    previous_modal: Decimal | None
    change_percent: float | None
    price_date: date
