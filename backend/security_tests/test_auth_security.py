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


@pytest.mark.parametrize("missing", ["SMTP_HOST", "SMTP_USERNAME", "SMTP_PASSWORD", "SMTP_FROM_EMAIL"])
def test_smtp_sender_rejects_incomplete_configuration_before_account_action(monkeypatch, missing):
    from app.services import email_delivery

    values = dict(EMAIL_PROVIDER="smtp", SMTP_HOST="smtp.example.com", SMTP_USERNAME="sender@example.com",
                  SMTP_PASSWORD="test-only-password", SMTP_FROM_EMAIL="sender@example.com")
    values[missing] = " "
    settings = Settings(_env_file=None, JWT_SECRET_KEY="test-only-secret-that-is-at-least-32-chars", **values)
    monkeypatch.setattr(email_delivery, "get_settings", lambda: settings)
    with pytest.raises(email_delivery.EmailDeliveryUnavailable, match="configuration is incomplete"):
        email_delivery.get_email_sender()


def test_configured_smtp_sender_can_be_selected_without_network(monkeypatch):
    from app.services import email_delivery

    settings = Settings(_env_file=None, JWT_SECRET_KEY="test-only-secret-that-is-at-least-32-chars",
                        EMAIL_PROVIDER="smtp", SMTP_HOST="smtp.example.com", SMTP_USERNAME="sender@example.com",
                        SMTP_PASSWORD="test-only-password", SMTP_FROM_EMAIL="sender@example.com")
    monkeypatch.setattr(email_delivery, "get_settings", lambda: settings)
    assert isinstance(email_delivery.get_email_sender(), email_delivery.SMTPEmailSender)


@pytest.mark.parametrize(("action", "expiry"), [("verify-email", "24 hours"), ("reset-password", "30 minutes")])
def test_account_email_has_branded_plaintext_and_html_without_remote_assets(action, expiry):
    from app.services.email_delivery import BRAND_CID, account_action_email

    link = f"https://app.example.com/{action}#token=synthetic-token"
    mail = account_action_email("owner@example.com", action, link)
    assert mail.text.endswith(link)
    assert expiry in mail.text and expiry in mail.html
    assert "KrishiNect" in mail.text and "KrishiNect" in mail.html
    assert f'href="{link}"' in mail.html
    assert "single-use" in mail.text and "single-use" in mail.html
    assert f'src="cid:{BRAND_CID}"' in mail.html
    assert 'src="http' not in mail.html
    assert mail.brand_png and mail.brand_png.startswith(b"\x89PNG\r\n\x1a\n")


@pytest.mark.asyncio
async def test_smtp_uses_starttls_before_credentials_and_multipart_mail(monkeypatch):
    from unittest.mock import MagicMock
    from app.services import email_delivery

    settings = Settings(_env_file=None, JWT_SECRET_KEY="test-only-secret-that-is-at-least-32-chars",
                        EMAIL_PROVIDER="smtp", SMTP_HOST="smtp.example.com", SMTP_USERNAME="sender@example.com",
                        SMTP_PASSWORD="test-only-password", SMTP_FROM_EMAIL="sender@example.com")
    monkeypatch.setattr(email_delivery, "get_settings", lambda: settings)
    sender = MagicMock()
    transport = sender.return_value.__enter__.return_value
    monkeypatch.setattr(email_delivery.smtplib, "SMTP", sender)
    message = email_delivery.account_action_email("owner@example.com", "verify-email", "https://app.example.com/verify-email#token=test")
    await email_delivery.SMTPEmailSender().send(message)
    assert [call[0] for call in transport.method_calls] == ["starttls", "login", "send_message"]
    sent = transport.send_message.call_args.args[0]
    assert sent.get_content_type() == "multipart/alternative"
    assert sent["To"] == "owner@example.com"
    assert message.text in sent.get_body(preferencelist=("plain",)).get_content()
    assert message.html in sent.get_body(preferencelist=("html",)).get_content()
    images = [part for part in sent.walk() if part.get_content_type() == "image/png"]
    assert len(images) == 1
    assert images[0]["Content-ID"] == f"<{email_delivery.BRAND_CID}>"
    assert images[0].get_content_disposition() == "inline"
    assert images[0].get_payload(decode=True) == message.brand_png
