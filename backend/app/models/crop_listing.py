"""
KrishiNect - models/crop_listing.py

Purpose:
    Marketplace crop listing entity.

Responsibilities:
    - price, quantity, unit, status, farmer ownership
    - Link to crop_category

Future Dependencies:
    - crop_service, crops router, frontend marketplace

TODOs:
    - Indexes on status, category_id, created_at for search
"""

from decimal import Decimal
from typing import Optional

from app.core.constants import ListingStatus


class CropListingModelPlaceholder:
    id: Optional[str] = None
    farmer_id: Optional[str] = None
    category_id: Optional[str] = None
    title: str = ""
    description: Optional[str] = None
    price_per_unit: Decimal = Decimal("0")
    quantity: Decimal = Decimal("0")
    unit: str = "quintal"
    status: ListingStatus = ListingStatus.DRAFT
