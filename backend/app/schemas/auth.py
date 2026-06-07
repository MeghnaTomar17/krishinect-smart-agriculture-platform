"""
KrishiNect - schemas/auth.py

Purpose:
    Pydantic schemas for login, registration, and token responses.

Responsibilities:
    - FarmerRegister, BuyerRegister, LoginRequest, TokenResponse

Future Dependencies:
    - auth router, auth_service

TODOs:
    - Email validation, password strength rules
"""

from typing import Optional

# TODO: from pydantic import BaseModel, EmailStr


class LoginRequestPlaceholder:
    email: str = ""
    password: str = ""


class TokenResponsePlaceholder:
    access_token: str = ""
    token_type: str = "bearer"
    role: Optional[str] = None
