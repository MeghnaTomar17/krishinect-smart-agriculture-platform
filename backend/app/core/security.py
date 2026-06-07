"""
KrishiNect - core/security.py

Purpose:
    Password hashing and JWT token creation/validation utilities.

Responsibilities:
    - Hash and verify passwords
    - Encode/decode access tokens with role claims

Future Dependencies:
    - auth_service, auth router, auth_middleware
    - Farmer/Buyer RBAC enforcement in dependencies.py

TODOs:
    - Integrate passlib/bcrypt and python-jose or PyJWT
    - Add refresh token strategy and token blacklist (optional Redis)
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Optional


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password. TODO: use passlib CryptContext."""
    raise NotImplementedError("Phase 1: implement password hashing")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash. TODO: use passlib."""
    raise NotImplementedError("Phase 1: implement password verification")


def create_access_token(
    subject: str,
    role: str,
    expires_delta: Optional[timedelta] = None,
    extra_claims: Optional[dict[str, Any]] = None,
) -> str:
    """Create JWT access token. TODO: sign with Settings.JWT_SECRET_KEY."""
    _ = (subject, role, expires_delta, extra_claims, datetime.now(timezone.utc))
    raise NotImplementedError("Phase 1: implement JWT encoding")


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate JWT. TODO: handle expired/invalid tokens."""
    raise NotImplementedError("Phase 1: implement JWT decoding")
