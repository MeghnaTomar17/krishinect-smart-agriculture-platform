"""Disposable-PostgreSQL tests for persistent authentication lifecycle behavior."""

import asyncio
import re
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings
from app.core.constants import UserRole
from app.core.security import create_access_token, hash_opaque_token, hash_password
from app.models.auth_session import AuthActionToken, AuthRefreshToken, AuthSession
from app.models.user import User
from app.services.auth_service import AuthService
from app.services.email_delivery import _memory_sender

pytestmark = pytest.mark.asyncio


async def _register(client, *, password: str = "securepass123", verify: bool = True, role: str = "farmer"):
    _memory_sender.messages.clear()
    email = f"auth-{uuid.uuid4().hex}@example.com"
    response = await client.post(
        f"/api/v1/auth/register/{role}",
        json={"email": email, "password": password, "display_name": "Auth Test"},
    )
    assert response.status_code == 202
    token = _action_token(_memory_sender.messages[0])
    if not verify:
        return email, None
    assert (await client.post(
        "/api/v1/auth/email/verification/confirm", json={"token": token}
    )).status_code == 204
    login = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    return email, login.json()["access_token"]


def _csrf(client) -> str:
    token = client.cookies.get("krishinect_csrf")
    assert token
    return token


def _action_token(message) -> str:
    match = re.search(r"[#?&]token=([A-Za-z0-9_-]+)", message.text)
    assert match
    return match.group(1)


async def test_refresh_rotation_and_reuse_revokes_all_sessions(client):
    _, access_token = await _register(client)
    old_refresh = client.cookies.get("krishinect_refresh")
    old_csrf = _csrf(client)
    assert old_refresh

    response = await client.post(
        "/api/v1/auth/refresh", headers={"X-CSRF-Token": old_csrf}
    )
    assert response.status_code == 200
    assert response.json()["access_token"] != access_token
    new_refresh = client.cookies.get("krishinect_refresh")
    new_csrf = _csrf(client)
    assert new_refresh and new_refresh != old_refresh

    client.cookies.set("krishinect_refresh", old_refresh, path="/api/v1/auth")
    replay = await client.post(
        "/api/v1/auth/refresh", headers={"X-CSRF-Token": new_csrf}
    )
    assert replay.status_code == 401
    assert (await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {access_token}"})).status_code == 401


async def test_refresh_requires_double_submit_csrf(client):
    await _register(client)
    response = await client.post("/api/v1/auth/refresh")
    assert response.status_code == 403


async def test_session_cookies_are_httponly_and_csrf_cookie_is_separate(client):
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "grandfathered-test@example.com", "password": "incorrect-password"},
    )
    # Even unsuccessful login responses cannot issue authentication cookies.
    assert response.status_code == 401
    email, _ = await _register(client)
    response = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": "securepass123"}
    )
    cookies = response.headers.get_list("set-cookie")
    refresh_cookie = next(cookie for cookie in cookies if cookie.startswith("krishinect_refresh="))
    csrf_cookie = next(cookie for cookie in cookies if cookie.startswith("krishinect_csrf="))
    assert "HttpOnly" in refresh_cookie
    assert "HttpOnly" not in csrf_cookie
    assert "SameSite=lax" in refresh_cookie
    assert "Path=/api/v1/auth" in refresh_cookie


async def test_logout_revokes_current_session(client):
    _, token = await _register(client)
    response = await client.post(
        "/api/v1/auth/logout", headers={"X-CSRF-Token": _csrf(client)}
    )
    assert response.status_code == 204
    assert (await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})).status_code == 401


async def test_session_list_and_individual_revocation(client):
    email, first_token = await _register(client)
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "securepass123"},
    )
    assert login.status_code == 200
    second_token = login.json()["access_token"]
    sessions = await client.get(
        "/api/v1/auth/sessions", headers={"Authorization": f"Bearer {second_token}"}
    )
    assert sessions.status_code == 200
    assert len(sessions.json()) == 2
    current = next(item for item in sessions.json() if item["is_current"])
    other = next(item for item in sessions.json() if not item["is_current"])
    assert current["id"] != other["id"]
    revoke = await client.delete(
        f"/api/v1/auth/sessions/{other['id']}",
        headers={"Authorization": f"Bearer {second_token}"},
    )
    assert revoke.status_code == 204
    assert (await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {first_token}"})).status_code == 401
    assert (await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {second_token}"})).status_code == 200


async def test_logout_all_revokes_sessions_from_all_devices(client):
    email, first_token = await _register(client)
    login = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": "securepass123"}
    )
    second_token = login.json()["access_token"]
    response = await client.post(
        "/api/v1/auth/logout-all", headers={"Authorization": f"Bearer {second_token}"}
    )
    assert response.status_code == 204
    for token in (first_token, second_token):
        assert (await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})).status_code == 401


async def test_password_change_rotates_current_session_and_invalidates_others(client):
    email, old_token = await _register(client)
    response = await client.post(
        "/api/v1/auth/password/change",
        headers={"Authorization": f"Bearer {old_token}"},
        json={"current_password": "securepass123", "new_password": "new-secure-pass-456"},
    )
    assert response.status_code == 200
    new_token = response.json()["access_token"]
    assert (await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {old_token}"})).status_code == 401
    assert (await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {new_token}"})).status_code == 200
    assert (await client.post("/api/v1/auth/login", json={"email": email, "password": "securepass123"})).status_code == 401
    assert (await client.post("/api/v1/auth/login", json={"email": email, "password": "new-secure-pass-456"})).status_code == 200


async def test_password_reset_is_generic_single_use_and_revokes_sessions(client):
    _memory_sender.messages.clear()
    email, access_token = await _register(client)
    _memory_sender.messages.clear()
    existing = await client.post("/api/v1/auth/password/forgot", json={"email": email})
    unknown = await client.post(
        "/api/v1/auth/password/forgot", json={"email": f"missing-{uuid.uuid4().hex}@example.com"}
    )
    assert existing.status_code == unknown.status_code == 202
    assert existing.json() == unknown.json()
    assert len(_memory_sender.messages) == 1
    token = _action_token(_memory_sender.messages[-1])

    reset = await client.post(
        "/api/v1/auth/password/reset",
        json={"token": token, "new_password": "reset-secure-pass-789"},
    )
    assert reset.status_code == 204
    replay = await client.post(
        "/api/v1/auth/password/reset",
        json={"token": token, "new_password": "reset-secure-pass-789"},
    )
    assert replay.status_code == 400
    assert (await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {access_token}"})).status_code == 401
    assert (await client.post("/api/v1/auth/login", json={"email": email, "password": "reset-secure-pass-789"})).status_code == 200


async def test_email_verification_is_single_use_and_never_returns_token(client):
    _memory_sender.messages.clear()
    email, _ = await _register(client, verify=False)
    request = await client.post(
        "/api/v1/auth/email/verification/request",
        json={"email": email},
    )
    assert request.status_code == 202
    assert "token" not in request.text
    token = _action_token(_memory_sender.messages[-1])
    confirmed = await client.post("/api/v1/auth/email/verification/confirm", json={"token": token})
    assert confirmed.status_code == 204
    replay = await client.post("/api/v1/auth/email/verification/confirm", json={"token": token})
    assert replay.status_code == 400
    login = await client.post("/api/v1/auth/login", json={"email": email, "password": "securepass123"})
    profile = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {login.json()['access_token']}"})
    assert profile.status_code == 200
    assert profile.json()["email_verified_at"]


async def test_email_verification_request_is_generic_for_unknown_addresses(client):
    _memory_sender.messages.clear()
    known, _ = await _register(client, verify=False)
    _memory_sender.messages.clear()
    found = await client.post("/api/v1/auth/email/verification/request", json={"email": known})
    missing = await client.post(
        "/api/v1/auth/email/verification/request",
        json={"email": f"missing-{uuid.uuid4().hex}@example.com"},
    )
    assert found.status_code == missing.status_code == 202
    assert found.json() == missing.json()
    assert len(_memory_sender.messages) == 1


async def test_email_verification_token_expiration_is_enforced(client, isolated_test_session):
    _memory_sender.messages.clear()
    email, _ = await _register(client, verify=False)
    token = _action_token(_memory_sender.messages[0])
    action = (await isolated_test_session.execute(
        select(AuthActionToken).where(AuthActionToken.token_hash == hash_opaque_token(token))
    )).scalar_one()
    action.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    await isolated_test_session.commit()
    response = await client.post("/api/v1/auth/email/verification/confirm", json={"token": token})
    assert response.status_code == 400


async def test_expired_recovery_token_is_rejected(client, isolated_test_session: AsyncSession):
    _memory_sender.messages.clear()
    email, _ = await _register(client)
    _memory_sender.messages.clear()
    await client.post("/api/v1/auth/password/forgot", json={"email": email})
    token = _action_token(_memory_sender.messages[0])
    action_result = await isolated_test_session.execute(
        select(AuthActionToken).where(AuthActionToken.token_hash == hash_opaque_token(token))
    )
    action = action_result.scalar_one()
    action.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    await isolated_test_session.commit()
    response = await client.post(
        "/api/v1/auth/password/reset",
        json={"token": token, "new_password": "reset-secure-pass-789"},
    )
    assert response.status_code == 400


async def test_inactive_account_revokes_sessions_on_next_authenticated_request(client, isolated_test_session):
    email, token = await _register(client)
    user_result = await isolated_test_session.execute(select(User).where(User.email == email))
    user = user_result.scalar_one()
    user.is_active = False
    await isolated_test_session.commit()
    response = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    sessions = await isolated_test_session.execute(
        select(AuthSession).where(AuthSession.user_id == user.id)
    )
    assert all(session.revoked_at is not None for session in sessions.scalars().all())


async def test_access_token_expiration_is_enforced(client):
    _, current_token = await _register(client)
    from app.core.security import decode_access_token

    claims = decode_access_token(current_token)
    expired_token = create_access_token(
        subject=claims["sub"],
        role=claims["role"],
        session_id=claims["sid"],
        expires_delta=timedelta(seconds=-1),
    )
    response = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {expired_token}"})
    assert response.status_code == 401


async def test_login_rate_limit_is_shared_and_returns_retry_after(client):
    email = f"throttle-{uuid.uuid4().hex}@example.com"
    responses = [
        await client.post("/api/v1/auth/login", json={"email": email, "password": "incorrect-password"})
        for _ in range(11)
    ]
    assert all(response.status_code == 401 for response in responses[:10])
    assert responses[10].status_code == 429
    assert int(responses[10].headers["Retry-After"]) > 0


async def test_registration_rate_limit_applies_per_email(client):
    email = f"register-throttle-{uuid.uuid4().hex}@example.com"
    payload = {"email": email, "password": "securepass123", "display_name": "Throttle"}
    responses = [await client.post("/api/v1/auth/register/farmer", json=payload) for _ in range(6)]
    assert [response.status_code for response in responses[:5]] == [202] * 5
    assert responses[5].status_code == 429


async def test_refresh_replay_detected_under_concurrent_requests():
    """Use committed independent connections so PostgreSQL row locking is exercised."""
    engine = create_async_engine(get_settings().DATABASE_URL, poolclass=NullPool)
    maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    user_id = uuid.uuid4()
    raw_refresh = ""
    csrf = ""
    try:
        async with maker() as setup:
            user = User(
                id=user_id,
                email=f"race-{uuid.uuid4().hex}@example.com",
                hashed_password=hash_password("race-secure-pass-123"),
                role=UserRole.FARMER,
            )
            setup.add(user)
            await setup.flush()
            service = AuthService()
            issued = await service._create_session(setup, user)
            raw_refresh, csrf = issued.refresh_token, issued.csrf_token
            await setup.commit()

        async def attempt_refresh():
            async with maker() as session:
                try:
                    result = await AuthService().refresh(
                        session, refresh_token=raw_refresh, csrf_token=csrf
                    )
                    await session.commit()
                    return result
                except HTTPException as exc:
                    return exc

        results = await asyncio.gather(attempt_refresh(), attempt_refresh())
        assert sum(not isinstance(item, HTTPException) for item in results) == 1
        assert sum(isinstance(item, HTTPException) and item.status_code == 401 for item in results) == 1
        async with maker() as verify:
            stored = await verify.execute(select(AuthSession).where(AuthSession.user_id == user_id))
            assert all(row.revoked_at is not None for row in stored.scalars().all())
    finally:
        try:
            async with maker() as cleanup:
                await cleanup.execute(delete(User).where(User.id == user_id))
                await cleanup.commit()
        finally:
            await engine.dispose()


@pytest.mark.parametrize("role", ["farmer", "buyer"])
async def test_cookie_only_reload_restores_role_and_logout(client, role):
    email, login_access = await _register(client, role=role)
    original_refresh = client.cookies.get("krishinect_refresh")
    original_csrf = _csrf(client)
    # Model a reload: the cookie jar persists; the in-memory access token does not.
    assert (await client.get("/api/v1/users/me")).status_code == 401
    refreshed = await client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": original_csrf})
    assert refreshed.status_code == 200
    assert refreshed.json()["role"] == role
    assert refreshed.json()["access_token"] != login_access
    assert client.cookies.get("krishinect_refresh") != original_refresh
    assert _csrf(client) != original_csrf
    bearer = {"Authorization": f"Bearer {refreshed.json()['access_token']}"}
    me = await client.get("/api/v1/users/me", headers=bearer)
    assert me.status_code == 200
    assert (me.json()["email"], me.json()["role"]) == (email, role)
    own_path = "/api/v1/farmers/profile" if role == "farmer" else "/api/v1/buyers/profile"
    other_path = "/api/v1/buyers/profile" if role == "farmer" else "/api/v1/farmers/profile"
    assert (await client.get(own_path, headers=bearer)).status_code == 200
    assert (await client.get(other_path, headers=bearer)).status_code == 403
    assert (await client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": _csrf(client)})).status_code == 204
    assert (await client.get("/api/v1/users/me", headers=bearer)).status_code == 401
    assert (await client.post("/api/v1/auth/refresh")).status_code == 401


@pytest.mark.parametrize("state", ["expired", "revoked"])
async def test_inactive_session_cannot_restore_from_cookie(client, isolated_test_session, state):
    _, access = await _register(client)
    refresh = client.cookies.get("krishinect_refresh")
    assert refresh
    token = (await isolated_test_session.execute(
        select(AuthRefreshToken).where(AuthRefreshToken.token_hash == hash_opaque_token(refresh))
    )).scalar_one()
    session = await isolated_test_session.get(AuthSession, token.session_id)
    now = datetime.now(timezone.utc)
    if state == "expired":
        session.expires_at = now - timedelta(seconds=1)
    else:
        session.revoked_at = now
        session.revoke_reason = "user_revoked"
    await isolated_test_session.commit()
    response = await client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": _csrf(client)})
    assert response.status_code == 401
    assert (await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {access}"})).status_code == 401
