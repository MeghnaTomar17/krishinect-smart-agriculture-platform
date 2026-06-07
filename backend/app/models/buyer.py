"""
KrishiNect - models/buyer.py

Purpose:
    Buyer profile extension linked to User.

Responsibilities:
    - organization info, contact details
    - Messaging and marketplace browse context

Future Dependencies:
    - buyer_service, buyers router, message.py

TODOs:
    - Support business vs individual buyer types in schema
"""

from typing import Optional


class BuyerModelPlaceholder:
    id: Optional[str] = None
    user_id: Optional[str] = None
    display_name: str = ""
    organization: Optional[str] = None
    phone: Optional[str] = None
