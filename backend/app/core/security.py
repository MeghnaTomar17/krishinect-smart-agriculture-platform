"""Password hashing and JWT utilities."""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import bcrypt
from jose import JWTError, jwt

from app.core.config import get_settings

# Keep the existing Passlib bcrypt format and work factor. Using bcrypt
# directly avoids Passlib importing the deprecated Linux crypt module.
BCRYPT_ROUNDS = 12


def hash_password(plain_password: str) -> str:
    password = plain_password.encode("utf-8")
    if len(password) > 72:
        raise ValueError("Password must not exceed 72 UTF-8 bytes")
    if b"\x00" in password:
        raise ValueError("Password must not contain NUL bytes")
    return bcrypt.hashpw(password, bcrypt.gensalt(rounds=BCRYPT_ROUNDS)).decode("ascii")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        password = plain_password.encode("utf-8")
        if len(password) > 72 or b"\x00" in password:
            return False
        return bcrypt.checkpw(password, hashed_password.encode("ascii"))
    except (AttributeError, TypeError, ValueError):
        return False


def create_access_token(
    subject: str,
    role: str,
    session_id: str,
    expires_delta: Optional[timedelta] = None,
    extra_claims: Optional[dict[str, Any]] = None,
) -> str:
    settings = get_settings()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "sid": session_id,
        "jti": secrets.token_urlsafe(18),
        "iss": "krishinect-api",
        "aud": "krishinect-client",
        "iat": datetime.now(timezone.utc),
        "nbf": datetime.now(timezone.utc),
        "exp": expire,
    }
    if extra_claims:
        reserved = {"sub", "role", "sid", "jti", "iss", "aud", "iat", "nbf", "exp"}
        if reserved.intersection(extra_claims):
            raise ValueError("Additional JWT claims cannot override security claims")
        payload.update(extra_claims)
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        return jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=["HS256"],
            audience="krishinect-client",
            issuer="krishinect-api",
            options={
                "require_exp": True,
                "require_iat": True,
                "require_nbf": True,
                "require_sub": True,
                "require_jti": True,
                "require_aud": True,
                "require_iss": True,
            },
        )
    except JWTError as exc:
        raise ValueError("Invalid or expired token") from exc


def hash_opaque_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_opaque_token() -> str:
    return secrets.token_urlsafe(48)
