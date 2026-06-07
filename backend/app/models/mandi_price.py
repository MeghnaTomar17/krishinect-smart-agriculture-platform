"""
KrishiNect - models/mandi_price.py

Purpose:
    Mandi (market) price records by state, crop, and date.

Responsibilities:
    - Historical price storage for charts and future forecasting
    - State and mandi market identifiers

Future Dependencies:
    - mandi_service, price_forecasting AI placeholder
    - docs/database-schema.md mandi_prices

TODOs:
    - Partitioning by date for scale
    - Composite index (state, crop_id, price_date)
"""

from datetime import date
from decimal import Decimal
from typing import Optional


class MandiPriceModelPlaceholder:
    id: Optional[str] = None
    crop_id: Optional[str] = None
    state: str = ""
    mandi_name: Optional[str] = None
    price_min: Optional[Decimal] = None
    price_max: Optional[Decimal] = None
    price_modal: Optional[Decimal] = None
    price_date: Optional[date] = None
