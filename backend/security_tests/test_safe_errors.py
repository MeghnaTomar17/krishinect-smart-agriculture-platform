"""Database-independent regression tests for safe API error handling."""

import json
import logging
import os
import sys
import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import Settings
from app.core.constants import UserRole
from app.core.dependencies import require_role
from app.schemas.auth import FarmerRegisterRequest
from app.services.auth_service import AuthService
from security_tests.async_helpers import run_immediate

_SKIP_REAL_ASYNC_ON_MANAGED_WINDOWS = (
    sys.platform == "win32" and os.environ.get("KRISHINECT_ENABLE_WINDOWS_ASYNC_TESTS") != "1"
)
from sqlalchemy.exc import IntegrityError
from app.core.errors import (
    http_error_handler,
    request_validation_error_handler,
    unexpected_error_handler,
)


def test_admin_role_guard_fails_closed_for_non_admin_users() -> None:
    guard = require_role(UserRole.ADMIN)
    assert guard(MagicMock(role=UserRole.ADMIN)).role == UserRole.ADMIN
    with pytest.raises(HTTPException) as raised:
        guard(MagicMock(role=UserRole.BUYER))
    assert raised.value.status_code == 403
    assert raised.value.detail == "Requires admin role"


def test_validation_response_never_serializes_rejected_input() -> None:
    secret = "submitted-password-" + "x" * 140
    error = RequestValidationError(
        [
            {
                "type": "value_error",
                "loc": ("body", "password"),
                "msg": "Invalid value",
                "input": secret,
            }
        ]
    )

    response = request_validation_error_handler(None, error)
    body = response.body.decode()

    assert response.status_code == 422
    assert secret not in body
    assert json.loads(body) == {
        "detail": "Request validation failed",
        "code": "VALIDATION_ERROR",
    }


def test_invalid_geojson_gets_safe_actionable_validation_detail() -> None:
    error = RequestValidationError([{
        "type": "value_error",
        "loc": ("body", "geojson", "geometry"),
        "msg": "Invalid polygon",
        "input": {"coordinates": "sensitive caller data"},
    }])
    response = request_validation_error_handler(None, error)

    assert response.status_code == 422
    assert "sensitive caller data" not in response.body.decode()
    assert json.loads(response.body) == {
        "detail": "Farm geometry is invalid. Check its type, WGS84 coordinates, closed rings, and topology.",
        "code": "INVALID_GEOMETRY",
    }


def test_http_errors_use_stable_shape_and_do_not_expose_non_string_detail() -> None:
    response = http_error_handler(
        None,
        StarletteHTTPException(status_code=409, detail={"password": "sensitive"}),
    )

    assert response.status_code == 409
    assert json.loads(response.body) == {"detail": "Request failed", "code": "HTTP_409"}


def test_http_error_does_not_echo_token_like_string_detail() -> None:
    secret = "eyJhbGciOiJIUzI1NiJ9.private.access-token"
    response = http_error_handler(None, StarletteHTTPException(status_code=400, detail=secret))
    body = response.body.decode()

    assert secret not in body
    assert json.loads(body) == {"detail": "Request failed", "code": "HTTP_400"}


def test_http_error_preserves_allowlisted_safe_detail() -> None:
    response = http_error_handler(
        None,
        StarletteHTTPException(status_code=401, detail="Could not validate credentials"),
    )
    assert json.loads(response.body) == {
        "detail": "Could not validate credentials",
        "code": "HTTP_401",
    }


def test_unexpected_errors_are_generic_and_logs_omit_exception_message(caplog) -> None:
    secret = "database-error-containing-sensitive-value"
    caplog.set_level(logging.ERROR, logger="app.core.errors")

    response = unexpected_error_handler(None, RuntimeError(secret))

    assert response.status_code == 500
    assert secret not in response.body.decode()
    assert secret not in caplog.text
    assert json.loads(response.body) == {
        "detail": "Internal server error",
        "code": "INTERNAL_ERROR",
    }


def test_production_settings_reject_short_secrets_and_local_cors() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, APP_ENV="production", JWT_SECRET_KEY="short")

    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            APP_ENV="production",
            JWT_SECRET_KEY="s" * 40,
            CORS_ORIGINS=["http://localhost:5173"],
        )


def test_application_lifecycle_only_disposes_database_engine_on_shutdown() -> None:
    import ast
    import importlib
    import inspect

    from app.main import app

    assert app.router.on_startup == []
    tree = ast.parse(inspect.getsource(importlib.import_module("app.main")))
    forbidden = {"run_migrations", "seed_mandi_prices"}
    database_modules = {"app.database.migrations", "app.database.seed"}
    assert not any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in forbidden
        for node in ast.walk(tree)
    )
    assert not any(
        isinstance(node, ast.ImportFrom) and node.module in database_modules
        or isinstance(node, ast.Import) and any(alias.name in database_modules for alias in node.names)
        for node in ast.walk(tree)
    )
    lifespan = next(
        node for node in tree.body if isinstance(node, ast.AsyncFunctionDef) and node.name == "lifespan"
    )
    assert any(
        isinstance(node, ast.Await)
        and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Name)
        and node.value.func.id == "dispose_engine"
        for node in ast.walk(lifespan)
    )
    assert app.router.on_startup == []
    assert app.router.lifespan_context is not None


def test_application_registers_safe_validation_handler() -> None:
    from app.main import app

    assert app.exception_handlers[RequestValidationError] is request_validation_error_handler


def _duplicate_registration_case(monkeypatch):
    monkeypatch.setattr("app.services.auth_service.hash_password", lambda _: "hashed-test-password")
    existing_user_id = uuid.uuid4()
    first_query = MagicMock()
    first_query.scalar_one_or_none.return_value = None
    duplicate_query = MagicMock()
    duplicate_query.scalar_one_or_none.return_value = existing_user_id

    db = MagicMock()
    db.execute = AsyncMock(side_effect=[first_query, duplicate_query])
    db.flush = AsyncMock(
        side_effect=IntegrityError("insert", {}, RuntimeError("unique constraint"))
    )
    db.rollback = AsyncMock()

    payload = FarmerRegisterRequest(
        email="farmer@example.com",
        password="long-enough-password",
        display_name="Farmer",
    )

    return db, payload


async def _attempt_duplicate_registration(db, payload) -> None:
    result = await AuthService().register_farmer(db, payload)
    assert result is None


def test_concurrent_duplicate_registration_is_generic_without_loop(monkeypatch) -> None:
    db, payload = _duplicate_registration_case(monkeypatch)
    run_immediate(_attempt_duplicate_registration(db, payload))
    db.rollback.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.skipif(
    _SKIP_REAL_ASYNC_ON_MANAGED_WINDOWS,
    reason="Opt in only when Windows asyncio socket-pair initialization is supported",
)
async def test_concurrent_duplicate_registration_is_generic_with_event_loop(monkeypatch) -> None:
    db, payload = _duplicate_registration_case(monkeypatch)
    await _attempt_duplicate_registration(db, payload)
    db.rollback.assert_awaited_once()
