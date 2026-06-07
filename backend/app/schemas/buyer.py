"""
KrishiNect - schemas/buyer.py

Purpose:
    Buyer profile request/response schemas.

Future Dependencies:
    - buyers router, buyer_service

TODOs:
    - BuyerCreate, BuyerRead, BuyerUpdate
"""

class BuyerProfilePlaceholder:
    display_name: str = ""
    organization: str | None = None
