"""Disposable-only Google account lifecycle integration (provider exchange mocked)."""

from datetime import datetime, timezone
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.core.constants import UserRole
from app.core.security import hash_password
from app.models.google_auth import GoogleIdentity
from app.models.user import User
from app.routers import google_auth
from app.services.email_delivery import _memory_sender
from app.services.google_oidc import GoogleClaims

pytestmark = pytest.mark.asyncio
PREFIX = "/api/v1/auth/google"
ORIGIN = "http://127.0.0.1:5173"
HEADERS = {"Origin": ORIGIN}


@pytest.fixture
def provider(monkeypatch):
    configured = get_settings().model_copy(update={"GOOGLE_OAUTH_ENABLED": True, "FRONTEND_BASE_URL": ORIGIN,
        "GOOGLE_OAUTH_CLIENT_ID": "test.apps.googleusercontent.com",
        "GOOGLE_OAUTH_REDIRECT_URI": f"{ORIGIN}{PREFIX}/callback"})
    monkeypatch.setattr(google_auth, "get_settings", lambda: configured)
    exchange = AsyncMock()
    monkeypatch.setattr(google_auth, "exchange_code", exchange)
    return exchange


async def start(client, *, bearer=None, password=None):
    response = await client.post(f"{PREFIX}/link/start" if bearer else f"{PREFIX}/start",
        headers=HEADERS | ({"Authorization": f"Bearer {bearer}"} if bearer else {}),
        json={"current_password": password} if bearer else {})
    assert response.status_code == 200, response.status_code
    return parse_qs(urlsplit(response.json()["authorization_url"]).query)["state"][0]


async def callback(client, state, expected):
    response = await client.get(f"{PREFIX}/callback", params={"code": "mock-provider-code", "state": state}, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == f"{ORIGIN}/google-auth?status={expected}"
    assert response.headers["referrer-policy"] == "no-referrer"
    return response


@pytest.mark.parametrize("role", ["farmer", "buyer"])
async def test_passwordless_onboarding_repeat_login_and_revocation(client, isolated_test_session, provider, role):
    email = f"qa-{uuid4().hex}@gmail.com"
    subject = uuid4().hex
    provider.return_value = GoogleClaims(subject, email, "OAuth QA", True)
    _memory_sender.messages.clear()
    state = await start(client)
    await callback(client, state, "onboarding")
    assert (await client.get(f"{PREFIX}/onboarding")).json()["email"] == email
    assert (await client.get("/api/v1/users/me")).status_code == 401
    assert (await client.post(f"{PREFIX}/onboarding", headers=HEADERS, json={"role": "admin", "display_name": "QA"})).status_code == 422
    response = await client.post(f"{PREFIX}/onboarding", headers=HEADERS, json={"role": role, "display_name": "QA"})
    assert response.status_code == 200 and response.json()["role"] == role
    token = response.json()["access_token"]
    me = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.json()["email"] == email
    user = (await isolated_test_session.execute(select(User).where(User.email == email))).scalar_one()
    assert user.hashed_password is None and user.email_verified_at is not None
    ident = (await isolated_test_session.execute(select(GoogleIdentity).where(GoogleIdentity.subject == subject))).scalar_one()
    assert ident.user_id == user.id
    assert (await client.post(f"{PREFIX}/onboarding", headers=HEADERS, json={"role": role, "display_name": "QA"})).status_code == 400
    assert (await client.post("/api/v1/auth/password/forgot", json={"email": email})).status_code == 202
    assert not _memory_sender.messages
    assert (await client.post("/api/v1/auth/login", json={"email": email, "password": "cannot-login-123"})).status_code == 401
    csrf = client.cookies.get("krishinect_csrf")
    assert csrf and (await client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})).status_code == 204
    assert (await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})).status_code == 401
    await callback(client, await start(client), "success")
    csrf = client.cookies.get("krishinect_csrf")
    refreshed = await client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": csrf})
    assert refreshed.status_code == 200 and refreshed.json()["role"] == role
    await callback(client, state, "error")  # Consumed state cannot be reused.


async def test_existing_email_requires_password_reauthentication_to_link(client, isolated_test_session, provider):
    email, password, subject = f"qa-{uuid4().hex}@example.com", "safe-password-123", uuid4().hex
    user = User(email=email, role=UserRole.FARMER, hashed_password=hash_password(password), email_verified_at=datetime.now(timezone.utc))
    isolated_test_session.add(user); await isolated_test_session.commit()
    provider.return_value = GoogleClaims(subject, email, "QA", False)
    await callback(client, await start(client), "collision")
    assert (await isolated_test_session.execute(select(GoogleIdentity).where(GoogleIdentity.subject == subject))).scalar_one_or_none() is None
    login = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    token = login.json()["access_token"]
    wrong = await client.post(f"{PREFIX}/link/start", headers=HEADERS | {"Authorization": f"Bearer {token}"}, json={"current_password": "incorrect-password"})
    assert wrong.status_code == 403
    await callback(client, await start(client, bearer=token, password=password), "linked")
    identity = (await isolated_test_session.execute(select(GoogleIdentity).where(GoogleIdentity.subject == subject))).scalar_one()
    assert identity.user_id == user.id and user.role == UserRole.FARMER
    await callback(client, await start(client), "success")


async def test_no_admin_link_or_unsupported_verified_email_onboarding(client, isolated_test_session, provider):
    email = f"qa-{uuid4().hex}@example.com"
    password = "safe-password-123"
    admin = User(email=email, role=UserRole.ADMIN, hashed_password=hash_password(password), email_verified_at=datetime.now(timezone.utc))
    isolated_test_session.add(admin); await isolated_test_session.commit()
    provider.return_value = GoogleClaims(uuid4().hex, email, "Admin QA", False)
    await callback(client, await start(client), "collision")
    login = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    rejected = await client.post(f"{PREFIX}/link/start", headers=HEADERS | {"Authorization": f"Bearer {login.json()['access_token']}"}, json={"current_password": password})
    assert rejected.status_code == 403
    provider.return_value = GoogleClaims(uuid4().hex, f"qa-{uuid4().hex}@example.com", "QA", False)
    await callback(client, await start(client), "error")
