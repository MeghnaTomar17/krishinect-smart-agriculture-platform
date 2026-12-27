"""Database-independent checks of prediction RBAC and optional session identity."""

import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException
from fastapi.routing import APIRoute
from starlette.requests import Request

from app.core.constants import UserRole
from app.core.dependencies import get_current_session, get_current_user, get_optional_current_user, oauth2_scheme
from app.core.security import create_access_token
from app.routers import fertilizer_recommendations, recommendations
from app.routers.rate_limits import limit_predictions
from security_tests.async_helpers import run_immediate


@pytest.mark.parametrize("router", [recommendations.router, fertilizer_recommendations.router])
@pytest.mark.parametrize("role", list(UserRole))
def test_prediction_route_enforces_farmer_role(router, role):
    route = next(route for route in router.routes if isinstance(route, APIRoute))
    guard = next(dep for dep in route.dependant.dependencies if dep.name == "_farmer")
    current_user = next(dep for dep in guard.dependencies if dep.call is get_current_user)
    session = next(dep for dep in current_user.dependencies if dep.call is get_current_session)
    assert any(dep.call is oauth2_scheme for dep in session.dependencies)
    user = SimpleNamespace(role=role)
    if role == UserRole.FARMER:
        assert guard.call(user) is user
    else:
        with pytest.raises(HTTPException) as error:
            guard.call(user)
        assert error.value.status_code == 403


def test_missing_bearer_token_is_rejected():
    request = Request({"type": "http", "headers": []})
    with pytest.raises(HTTPException) as error:
        run_immediate(oauth2_scheme(request))
    assert error.value.status_code == 401
    assert error.value.headers == {"WWW-Authenticate": "Bearer"}


def _result(value):
    result = MagicMock()
    result.scalar_one_or_none.return_value = value
    return result


@pytest.mark.parametrize("session_exists, role_matches", [(True, True), (False, True), (True, False)])
def test_optional_auth_checks_session_and_role(session_exists, role_matches):
    user_id, session_id = uuid.uuid4(), uuid.uuid4()
    user = SimpleNamespace(id=user_id, role=UserRole.FARMER if role_matches else UserRole.BUYER, is_active=True)
    session = SimpleNamespace(user_id=user_id) if session_exists else None
    db = AsyncMock()
    db.execute.side_effect = [_result(session), _result(user), _result(user)]
    token = create_access_token(str(user_id), UserRole.FARMER.value, str(session_id))
    if session_exists and role_matches:
        assert run_immediate(get_optional_current_user(token, db)) is user
    else:
        with pytest.raises(HTTPException) as error:
            run_immediate(get_optional_current_user(token, db))
        assert error.value.status_code == 401


def test_optional_auth_allows_anonymous_but_rejects_invalid_token():
    db = AsyncMock()
    assert run_immediate(get_optional_current_user(None, db)) is None
    with pytest.raises(HTTPException) as error:
        run_immediate(get_optional_current_user("invalid", db))
    assert error.value.status_code == 401
    db.execute.assert_not_awaited()


@pytest.mark.parametrize("endpoint, service_dependency, payload, result", [
    ("/api/v1/crop-recommendation", recommendations.get_recommendation_service,
     {"N": 90, "P": 42, "K": 43, "temperature": 25, "humidity": 82, "ph": 6.5, "rainfall": 203},
     {"crop": "rice", "confidence": 0.98, "top_predictions": [{"crop": "rice", "probability": 0.98}, {"crop": "jute", "probability": 0.01}, {"crop": "coconut", "probability": 0.003}], "model_version": "1.0.0"}),
    ("/api/v1/fertilizer-recommendation", fertilizer_recommendations.get_fertilizer_recommendation_service,
     {"District_Name": "Satara", "Soil_color": "Dark Brown", "Crop": "Wheat", "Nitrogen": 100.0, "Phosphorus": 45.0, "Potassium": 45.0, "pH": 6.5, "Rainfall": 500.0, "Temperature": 15.0},
     {"predicted_fertilizer": "19:19:19 NPK", "confidence": 0.95, "model_version": "1.0.0"}),
])
@pytest.mark.parametrize("identity, expected", [("farmer", 200), ("buyer", 403), ("admin", 403), ("anonymous", 401), ("invalid", 401), ("revoked", 401)])
@pytest.mark.asyncio
async def test_prediction_http_authorization(endpoint, service_dependency, payload, result, identity, expected):
    from httpx import ASGITransport, AsyncClient
    from app.core.dependencies import get_db
    from app.main import app

    user_id, session_id = uuid.uuid4(), uuid.uuid4()
    role = UserRole(identity) if identity in {role.value for role in UserRole} else UserRole.FARMER
    user = SimpleNamespace(id=user_id, role=role, is_active=True)
    session = None if identity == "revoked" else SimpleNamespace(user_id=user_id)
    db = AsyncMock()
    db.execute.side_effect = [_result(session), _result(user), _result(user)]
    service = SimpleNamespace(recommend=AsyncMock(return_value=result))
    headers = {} if identity == "anonymous" else {"Authorization": "Bearer " + (
        "invalid" if identity == "invalid" else create_access_token(str(user_id), role.value, str(session_id))
    )}

    async def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[service_dependency] = lambda: service
    # The limiter needs PostgreSQL; the route's own farmer guard still applies.
    app.dependency_overrides[limit_predictions] = lambda: None
    try:
        async with app.router.lifespan_context(app), AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(endpoint, json=payload, headers=headers)
        assert response.status_code == expected
        if expected == 200:
            assert response.json() == result
            service.recommend.assert_awaited_once()
        else:
            service.recommend.assert_not_awaited()
            if expected == 401:
                assert response.headers["WWW-Authenticate"] == "Bearer"
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(service_dependency, None)
        app.dependency_overrides.pop(limit_predictions, None)


@pytest.mark.asyncio
async def test_application_liveness_does_not_access_database(monkeypatch):
    from httpx import ASGITransport, AsyncClient
    from app.database import session
    from app.main import app

    def unexpected_database_access():
        pytest.fail("Liveness/startup must not access the database")

    monkeypatch.setattr(session, "get_engine", unexpected_database_access)
    async with app.router.lifespan_context(app), AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "krishinect-api"}
