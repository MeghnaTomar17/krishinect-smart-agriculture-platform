"""Provider-mocked Google OIDC security checks; no database or network access."""

import base64
import hashlib
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from urllib.parse import parse_qs, urlsplit

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
import jwt
from jwt.algorithms import RSAAlgorithm
from pydantic import ValidationError
from starlette.requests import Request

from app.core.config import Settings
from app.core.security import hash_opaque_token
from app.routers import google_auth
from app.services.google_oidc import GoogleOIDCError, authorization_url, verify_id_token


CLIENT = "test-client.apps.googleusercontent.com"
ORIGIN = "http://127.0.0.1:5173"
NONCE = "n" * 43


def settings(**overrides):
    values = dict(JWT_SECRET_KEY="test-only-secret-that-is-at-least-32-chars", APP_ENV="test",
                  FRONTEND_BASE_URL=ORIGIN, CORS_ORIGINS=[ORIGIN], GOOGLE_OAUTH_ENABLED=True,
                  GOOGLE_OAUTH_CLIENT_ID=CLIENT, GOOGLE_OAUTH_CLIENT_SECRET="synthetic-secret",
                  GOOGLE_OAUTH_REDIRECT_URI=f"{ORIGIN}/api/v1/auth/google/callback")
    return Settings(_env_file=None, **(values | overrides))


@pytest.fixture(scope="module")
def keypair():
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = private.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    public = RSAAlgorithm.to_jwk(private.public_key(), as_dict=True)
    return pem, {"keys": [public | {"kid": "test-key", "alg": "RS256", "use": "sig"}]}


def token(keypair, **changes):
    now = int(datetime.now(timezone.utc).timestamp())
    claims = {"iss": "https://accounts.google.com", "aud": CLIENT, "sub": "google-subject", "iat": now,
              "exp": now + 600, "nonce": NONCE, "email": "Verified@gmail.com", "email_verified": True, "name": "Farmer"}
    return jwt.encode(claims | changes, keypair[0], algorithm="RS256", headers={"kid": "test-key"})


def verify(keypair, **changes):
    return verify_id_token(token(keypair, **changes), keypair[1], client_id=CLIENT, nonce_hash=hash_opaque_token(NONCE))


def test_authorization_code_pkce_and_minimum_scopes():
    url = urlsplit(authorization_url(settings(), state="s" * 43, nonce=NONCE, verifier="v" * 43))
    query = parse_qs(url.query)
    assert url.scheme == "https" and url.netloc == "accounts.google.com"
    assert query["response_type"] == ["code"] and query["scope"] == ["openid email profile"]
    assert query["redirect_uri"] == [f"{ORIGIN}/api/v1/auth/google/callback"]
    assert query["code_challenge_method"] == ["S256"] and len(query["code_challenge"][0]) == 43
    assert query["nonce"] == [NONCE] and query["state"] == ["s" * 43]
    assert "client_secret" not in query and "access_type" not in query and "code_verifier" not in query


@pytest.mark.parametrize("overrides", [
    {"GOOGLE_OAUTH_CLIENT_SECRET": None}, {"GOOGLE_OAUTH_CLIENT_ID": ""},
    {"GOOGLE_OAUTH_REDIRECT_URI": "http://localhost:5173/api/v1/auth/google/callback"},
    {"GOOGLE_OAUTH_REDIRECT_URI": "https://other.example.com/api/v1/auth/google/callback"},
])
def test_enabled_requires_complete_exact_origin(overrides):
    with pytest.raises(ValidationError):
        settings(**overrides)


def test_valid_signature_and_verified_authoritative_email(keypair):
    claims = verify(keypair)
    assert claims.email == "verified@gmail.com" and claims.subject == "google-subject" and claims.authoritative_email
    assert verify(keypair, email="member@example.com", hd="example.com").authoritative_email
    assert not verify(keypair, email="member@example.com").authoritative_email


@pytest.mark.parametrize("changes", [
    {"iss": "https://evil.example.com"}, {"aud": "wrong-client"}, {"nonce": "wrong"}, {"exp": 1},
    {"email_verified": False}, {"email_verified": "true"}, {"sub": ""}, {"iat": 1},
    {"aud": [CLIENT, "other"], "azp": "other"},
])
def test_invalid_identity_claims_are_rejected(keypair, changes):
    with pytest.raises(GoogleOIDCError):
        verify(keypair, **changes)


def test_wrong_jwks_or_algorithm_is_rejected(keypair):
    with pytest.raises(GoogleOIDCError):
        verify_id_token(token(keypair), {"keys": []}, client_id=CLIENT, nonce_hash=hash_opaque_token(NONCE))
    forged = jwt.encode({"sub": "fake"}, "synthetic-test-secret-at-least-32-bytes", algorithm="HS256", headers={"kid": "test-key"})
    with pytest.raises(GoogleOIDCError):
        verify_id_token(forged, keypair[1], client_id=CLIENT, nonce_hash=hash_opaque_token(NONCE))


def test_oidc_access_token_hash_binding_is_preserved(keypair):
    access = "synthetic-provider-access-token"
    binding = base64.urlsafe_b64encode(hashlib.sha256(access.encode("ascii")).digest()[:16]).decode().rstrip("=")
    signed = token(keypair, at_hash=binding)
    kwargs = {"client_id": CLIENT, "nonce_hash": hash_opaque_token(NONCE)}
    assert verify_id_token(signed, keypair[1], access_token=access, **kwargs).subject == "google-subject"
    for invalid in (None, "", "different-access-token"):
        with pytest.raises(GoogleOIDCError):
            verify_id_token(signed, keypair[1], access_token=invalid, **kwargs)
    for invalid_hash in (None, 123, "wrong", "\u00e9"):
        with pytest.raises(GoogleOIDCError):
            verify_id_token(token(keypair, at_hash=invalid_hash), keypair[1], access_token=access, **kwargs)


def test_google_accepts_documented_issuer_alias_and_rejects_invalid_signature(keypair):
    assert verify(keypair, iss="accounts.google.com").subject == "google-subject"
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    forged_keys = {"keys": [RSAAlgorithm.to_jwk(other.public_key(), as_dict=True) | {"kid": "test-key", "alg": "RS256", "use": "sig"}]}
    with pytest.raises(GoogleOIDCError):
        verify_id_token(token(keypair), forged_keys, client_id=CLIENT, nonce_hash=hash_opaque_token(NONCE))


def request(query="", *, cookie="", origin=ORIGIN):
    return Request({"type": "http", "method": "GET", "path": "/api/v1/auth/google/callback",
                    "query_string": query.encode(), "headers": [(b"cookie", cookie.encode()), (b"origin", origin.encode())]})


@pytest.mark.asyncio
async def test_disabled_provider_and_mismatched_origin_fail_before_mutation(monkeypatch):
    monkeypatch.setattr(google_auth, "get_settings", lambda: settings(GOOGLE_OAUTH_ENABLED=False))
    db = AsyncMock()
    with pytest.raises(HTTPException) as exc:
        await google_auth.start(request(), Mock(), db)
    assert exc.value.status_code == 503
    db.execute.assert_not_awaited()
    monkeypatch.setattr(google_auth, "get_settings", settings)
    with pytest.raises(HTTPException) as exc:
        await google_auth.start(request(origin="https://evil.example.com"), Mock(), db)
    assert exc.value.status_code == 403
    db.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_state_consumption_checks_cookie_expiration_and_replay(monkeypatch):
    monkeypatch.setattr(google_auth, "get_settings", settings)
    raw_state, raw_browser = "s" * 43, "b" * 43
    req = request(f"state={raw_state}", cookie=f"krishinect_google_flow={raw_browser}")
    flow = SimpleNamespace(used_at=None, expires_at=datetime.now(timezone.utc) + timedelta(minutes=1),
                           verifier="v" * 43, nonce_hash=hash_opaque_token(NONCE),
                           browser_hash=hash_opaque_token(raw_browser), user_id=None, session_id=None)
    db = AsyncMock(); db.execute.return_value = Mock(scalar_one_or_none=lambda: flow)
    assert await google_auth._consume_flow(request(f"state={raw_state}"), db) is None
    assert await google_auth._consume_flow(request(f"state={raw_state}", cookie="krishinect_google_flow=" + "x" * 43), db) is None
    assert await google_auth._consume_flow(req, db) == ("v" * 43, flow.nonce_hash, None, None)
    assert flow.verifier is None and flow.used_at is not None
    assert await google_auth._consume_flow(req, db) is None
    flow.used_at = None; flow.verifier = "v" * 43; flow.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    assert await google_auth._consume_flow(req, db) is None
    assert db.commit.await_count == 1


@pytest.mark.asyncio
async def test_callback_cancellation_never_exchanges_code_and_redirect_is_fixed(monkeypatch):
    monkeypatch.setattr(google_auth, "get_settings", settings)
    monkeypatch.setattr(google_auth, "_rate_limit", AsyncMock())
    monkeypatch.setattr(google_auth, "_consume_flow", AsyncMock(return_value=("verifier", "nonce", None, None)))
    exchange = AsyncMock(); monkeypatch.setattr(google_auth, "exchange_code", exchange)
    response = await google_auth.callback(request("error=access_denied&redirect=https://evil.example.com"), AsyncMock())
    assert response.status_code == 303 and response.headers["location"] == f"{ORIGIN}/google-auth?status=error"
    assert response.headers["referrer-policy"] == "no-referrer" and response.headers["cache-control"] == "no-store"
    exchange.assert_not_awaited()


def test_onboarding_rejects_admin_role_and_injected_email():
    with pytest.raises(ValidationError):
        google_auth.GoogleOnboardingRequest(role="admin", display_name="Admin")
    with pytest.raises(ValidationError):
        google_auth.GoogleOnboardingRequest(role="farmer", display_name="Farmer", email="injected@example.com")
