"""
KrishiNect - models/farmer.py

Purpose:
    Farmer profile extension linked to User.

Responsibilities:
    - display_name, phone, address, verification status
    - Relationship to farms, crop listings

Future Dependencies:
    - farmer_service, farmers router, farm_location.py

TODOs:
    - Foreign key user_id unique constraint
"""

from typing import Optional


class FarmerModelPlaceholder:
    id: Optional[str] = None
    user_id: Optional[str] = None
    display_name: str = ""
    phone: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
