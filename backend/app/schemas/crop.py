"""
KrishiNect - schemas/crop.py

Purpose:
    Marketplace listing and category DTOs.

Future Dependencies:
    - crops router, crop_service, frontend crop types

TODOs:
    - CropListingCreate, CropListingRead, CropListingUpdate, filters
"""

class CropListingCreatePlaceholder:
    title: str = ""
    category_id: str = ""
    price_per_unit: float = 0.0
    quantity: float = 0.0
    unit: str = "quintal"
