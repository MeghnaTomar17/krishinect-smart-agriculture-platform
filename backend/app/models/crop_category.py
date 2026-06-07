"""
KrishiNect - models/crop_category.py

Purpose:
    Reference taxonomy for crops in marketplace and mandi modules.

Responsibilities:
    - name, slug, optional parent category

Future Dependencies:
    - crop_listing, mandi_price, mandi_service

TODOs:
    - Seed standard Indian crop categories
"""

from typing import Optional


class CropCategoryModelPlaceholder:
    id: Optional[str] = None
    name: str = ""
    slug: str = ""
    parent_id: Optional[str] = None
