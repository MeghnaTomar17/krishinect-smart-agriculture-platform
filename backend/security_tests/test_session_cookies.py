"""Verify the real cookie constructor and host/path transport, without any DB access."""
from datetime import datetime, timedelta, timezone
from http.cookies import SimpleCookie
from types import SimpleNamespace

import httpx
import pytest
from fastapi import Response

from app.core.config import Settings
from app.routers import auth


@pytest.mark.parametrize("secure", [False, True], ids=["loopback-http", "production-https"])
def test_session_cookie_rotation_attributes_and_transport(monkeypatch, secure):
    origin = "https://app.example.com" if secure else "http://127.0.0.1:5173"
    settings = Settings(
        _env_file=None,
        APP_ENV="production" if secure else "test",
        DATABASE_URL="postgresql+asyncpg://unused:unused@db.example.com/unused",
        JWT_SECRET_KEY="test-only-secret-that-is-at-least-32-chars",
        FRONTEND_BASE_URL=origin,
        CORS_ORIGINS=[origin],
        AUTH_COOKIE_SECURE=secure,
        EMAIL_PROVIDER="disabled",
    )
    monkeypatch.setattr(auth, "get_settings", lambda: settings)
    prefix = "__Host-" if secure else ""
    refresh_name = prefix + "krishinect_refresh"
    csrf_name = prefix + "krishinect_csrf"
    issued = SimpleNamespace(
        refresh_token="opaque-refresh-fixture",
        csrf_token="csrf-fixture",
        expires_at=datetime.now(timezone.utc) + timedelta(days=1),
    )
    response = Response()
    auth._set_session_cookies(response, issued)
    cookies = response.headers.getlist("set-cookie")
    assert len(cookies) == 2
    refresh, csrf = (next(c for c in cookies if c.startswith(name + "=")) for name in (refresh_name, csrf_name))
    assert "HttpOnly" in refresh and "HttpOnly" not in csrf
    for cookie in (refresh, csrf):
        assert "SameSite=lax" in cookie
        assert "Domain=" not in cookie
        assert ("; Secure" in cookie) is secure
        assert "Max-Age=" in cookie
    parsed = SimpleCookie()
    for cookie in cookies:
        parsed.load(cookie)
    assert parsed[csrf_name]["path"] == "/"
    assert parsed[refresh_name]["path"] == ("/" if secure else "/api/v1/auth")
    assert all(int(parsed[name]["max-age"]) > 0 for name in (refresh_name, csrf_name))

    # HTTPX's cookie jar exercises host/path/secure transport, not a browser UI.
    jar = httpx.Cookies()
    login = httpx.Request("POST", origin + "/api/v1/auth/login")
    jar.extract_cookies(httpx.Response(200, headers=response.raw_headers, request=login))
    request = httpx.Request("POST", origin + "/api/v1/auth/refresh")
    jar.set_cookie_header(request)
    assert refresh_name + "=" + issued.refresh_token in request.headers["cookie"]
    assert csrf_name + "=" + issued.csrf_token in request.headers["cookie"]
    other = httpx.Request("GET", origin + "/api/v1/users/me")
    jar.set_cookie_header(other)
    assert (refresh_name + "=" in other.headers.get("cookie", "")) is secure
    unrelated = httpx.Request("POST", "https://unrelated.example.net/api/v1/auth/refresh")
    jar.set_cookie_header(unrelated)
    assert "cookie" not in unrelated.headers
    if secure:
        insecure = httpx.Request("POST", "http://app.example.com/api/v1/auth/refresh")
        jar.set_cookie_header(insecure)
        assert "cookie" not in insecure.headers

    clear = Response()
    auth._clear_session_cookies(clear)
    jar.extract_cookies(httpx.Response(204, headers=clear.raw_headers, request=request))
    after_logout = httpx.Request("POST", origin + "/api/v1/auth/refresh")
    jar.set_cookie_header(after_logout)
    assert "cookie" not in after_logout.headers
