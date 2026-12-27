"""Analytics contracts backed exclusively by persisted platform data."""

from datetime import date
from decimal import Decimal
from pydantic import BaseModel, Field


class ListingActivityPoint(BaseModel):
    date: date
    count: int = Field(ge=0)


class QuantityByUnit(BaseModel):
    unit: str
    quantity: Decimal


class PriceByUnit(BaseModel):
    unit: str
    average_price_per_unit: Decimal
    listing_count: int


class FarmerAnalyticsRead(BaseModel):
    from_date: date
    to_date: date
    listings_created: list[ListingActivityPoint]
    current_status_counts: dict[str, int]
    available_quantity_by_unit: list[QuantityByUnit]
    average_listing_price_by_unit: list[PriceByUnit]
    farm_count: int
    farm_area_hectares: float
    sales_and_orders_available: bool = False
    crop_cycles_by_status: dict[str, int] = {}
    predictions_by_module: dict[str, int] = {}
    inquiries_by_status: dict[str, int] = {}
    soil_observations: int = 0


class BuyerAnalyticsRead(BaseModel):
    inquiries_by_status: dict[str, int]
    favorite_count: int
    conversation_count: int


class AdminAnalyticsContract(BaseModel):
    """Internal planning contract only; no admin route is exposed."""

    active_users: int
    suspended_users: int
    listings_by_status: dict[str, int]
    reports_open: int | None = None
    market_data_rows: int
