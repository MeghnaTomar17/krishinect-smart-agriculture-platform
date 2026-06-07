"""
KrishiNect - schemas/farmer.py

Purpose:
    Farmer profile request/response schemas.

Future Dependencies:
    - farmers router, farmer_service, Profile.tsx

TODOs:
    - FarmerCreate, FarmerRead, FarmerUpdate
"""

class FarmerProfilePlaceholder:
    display_name: str = ""
    phone: str | None = None
    district: str | None = None
    state: str | None = None
