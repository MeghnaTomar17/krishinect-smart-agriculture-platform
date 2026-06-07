"""
KrishiNect - models/user.py

Purpose:
    ORM model for platform users (authentication identity).

Responsibilities:
    - email, hashed_password, role, is_active
    - One-to-one extension to Farmer or Buyer profile

Future Dependencies:
    - auth_service, farmer.py, buyer.py schemas
    - docs/database-schema.md users table

TODOs:
    - Map SQLAlchemy model with UUID id and unique email index
"""

from typing import Optional

from app.core.constants import UserRole


class UserModelPlaceholder:
    """Placeholder until SQLAlchemy model is implemented."""

    id: Optional[str] = None
    email: str = ""
    hashed_password: str = ""
    role: UserRole = UserRole.FARMER
    is_active: bool = True
