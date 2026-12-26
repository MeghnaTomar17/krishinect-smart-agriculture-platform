"""Database-independent checks for JWT and auth configuration boundaries."""

from datetime import timedelta

import pytest
from jose import jwt
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password


def test_access_token_has_required_issuer_audience_session_and_expiration_claims() -> None:
    token = create_access_token("user-1", "farmer", "session-1")
    claims = decode_access_token(token)
    assert claims["sub"] == "user-1"
    assert claims["role"] == "farmer"
    assert claims["sid"] == "session-1"
    assert claims["iss"] == "krishinect-api"
    assert claims["aud"] == "krishinect-client"
    assert claims["exp"] > claims["iat"]
    assert claims["exp"] - claims["iat"] == get_settings().ACCESS_TOKEN_EXPIRE_MINUTES * 60


def test_short_lived_access_token_default_is_15_minutes() -> None:
    settings = Settings(_env_file=None, JWT_SECRET_KEY="test-only-secret-that-is-at-least-32-chars")
    assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 15
    assert settings.REFRESH_TOKEN_EXPIRE_DAYS == 30


def test_token_validation_rejects_wrong_algorithm_issuer_audience_and_expiration() -> None:
    settings = get_settings()
    payload = {
        "sub": "user-1",
        "role": "farmer",
        "sid": "session-1",
        "jti": "token-id",
        "iss": "wrong-issuer",
        "aud": "wrong-client",
        "iat": 1,
        "nbf": 1,
        "exp": 4_000_000_000,
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm="HS256")
    with pytest.raises(ValueError):
        decode_access_token(token)

    wrong_algorithm = jwt.encode(
        {
            "sub": "user-1",
            "role": "farmer",
            "sid": "session-1",
            "jti": "token-id",
            "iss": "krishinect-api",
            "aud": "krishinect-client",
            "iat": 1,
            "nbf": 1,
            "exp": 4_000_000_000,
        },
        settings.JWT_SECRET_KEY,
        algorithm="HS384",
    )
    with pytest.raises(ValueError):
        decode_access_token(wrong_algorithm)

    expired = create_access_token("user-1", "farmer", "session-1", expires_delta=timedelta(seconds=-1))
    with pytest.raises(ValueError):
        decode_access_token(expired)


def test_access_token_cannot_be_created_with_reserved_claim_overrides() -> None:
    with pytest.raises(ValueError):
        create_access_token("user-1", "farmer", "session-1", extra_claims={"role": "admin"})


def test_password_hashing_rejects_bcrypt_byte_truncation() -> None:
    with pytest.raises(ValueError):
        hash_password("é" * 37)
    assert verify_password("é" * 37, "not-a-hash") is False


def test_production_auth_requires_secure_cookie_https_and_real_email_configuration() -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            APP_ENV="production",
            JWT_SECRET_KEY="test-only-secret-that-is-at-least-32-chars",
            CORS_ORIGINS=["https://app.example.com"],
            FRONTEND_BASE_URL="https://app.example.com",
            AUTH_COOKIE_SECURE=False,
        )

    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            APP_ENV="production",
            JWT_SECRET_KEY="test-only-secret-that-is-at-least-32-chars",
            CORS_ORIGINS=["https://app.example.com"],
            FRONTEND_BASE_URL="https://app.example.com",
            AUTH_COOKIE_SECURE=True,
            EMAIL_PROVIDER="smtp",
        )
