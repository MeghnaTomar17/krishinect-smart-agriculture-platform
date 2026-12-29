"""Pytest fixtures."""

import os
import re
import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.database_safety import is_safe_test_database_configuration

# This suite applies migrations and creates data. Require an explicitly named
# disposable DB, test application mode, and separate mutation opt-in.
_test_database_url = os.environ.get("TEST_DATABASE_URL")
_safe_test_database_configured = is_safe_test_database_configuration(
    test_database_url=_test_database_url,
    app_environment=os.environ.get("APP_ENV"),
    mutation_opt_in=os.environ.get("KRISHINECT_ALLOW_TEST_DB_MUTATION"),
    disposable_acknowledgement=os.environ.get("KRISHINECT_TEST_DB_DISPOSABLE"),
)
if _safe_test_database_configured:
    os.environ["DATABASE_URL"] = _test_database_url
    os.environ.setdefault("EMAIL_PROVIDER", "memory")
else:
    # Prevent settings or application code from ever falling back to a local
    # .env DATABASE_URL when the explicit disposable-target gate is closed.
    os.environ["DATABASE_URL"] = "postgresql+asyncpg://blocked:blocked@127.0.0.1:1/blocked"

from app.core.config import get_settings

get_settings.cache_clear()

from app.database.migrations import run_migrations
from app.database.seed import seed_categories, seed_mandi_prices

from app.core.dependencies import get_db
from app.main import app
from app.services.email_delivery import _memory_sender


async def _verified_login(client: AsyncClient, email: str, password: str) -> str:
    _memory_sender.messages.clear()
    registration = await client.post(
        "/api/v1/auth/register/farmer",
        json={
            "email": email,
            "password": password,
            "display_name": "Test Farmer",
            "state": "Maharashtra",
            "district": "Pune",
        },
    )
    assert registration.status_code == 202
    match = re.search(r"[#?&]token=([A-Za-z0-9_-]+)", _memory_sender.messages[0].text)
    assert match is not None
    verified = await client.post(
        "/api/v1/auth/email/verification/confirm", json={"token": match.group(1)}
    )
    assert verified.status_code == 204
    login = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    return login.json()["access_token"]


@pytest.fixture(scope="session", autouse=True)
def apply_migrations() -> None:
    if not _safe_test_database_configured:
        pytest.skip(
            "Backend integration tests require TEST_DATABASE_URL naming a disposable test database, KRISHINECT_TEST_DB_DISPOSABLE=YES, APP_ENV=test, and KRISHINECT_ALLOW_TEST_DB_MUTATION=1"
        )
    run_migrations()


@pytest.fixture
async def isolated_test_session():
    """Roll back this test's writes; previously committed records remain visible."""
    engine = create_async_engine(get_settings().DATABASE_URL, poolclass=NullPool)
    connection = None
    transaction = None
    session = None
    try:
        connection = await engine.connect()
        transaction = await connection.begin()
        session = AsyncSession(
            bind=connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        yield session
    finally:
        try:
            if session is not None:
                await session.close()
        finally:
            try:
                if transaction is not None and transaction.is_active:
                    await transaction.rollback()
            finally:
                try:
                    if connection is not None:
                        await connection.close()
                finally:
                    await engine.dispose()


@pytest.fixture
async def client(isolated_test_session: AsyncSession) -> AsyncClient:
    async def override_get_db():
        yield isolated_test_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        try:
            yield ac
        finally:
            app.dependency_overrides.pop(get_db, None)


@pytest.fixture
async def seeded_db(isolated_test_session: AsyncSession):
    categories = await seed_categories(isolated_test_session)
    await seed_mandi_prices(isolated_test_session)
    return isolated_test_session, categories


@pytest.fixture
async def marketplace_category_id(isolated_test_session: AsyncSession):
    """An empty, unique catalogue scope inside the existing rollback transaction.

    Public feeds are intentionally global by default. Tests requiring an exact
    result set must opt into this category, not clear the owner's catalogue.
    """
    from app.models.crop_category import CropCategory

    marker = uuid.uuid4().hex
    category = CropCategory(name=f"Integration {marker}", slug=f"integration-{marker}")
    isolated_test_session.add(category)
    # Release only the session savepoint, not the fixture's outer transaction.
    await isolated_test_session.commit()
    return str(category.id)


@pytest.fixture
async def mandi_scope(isolated_test_session: AsyncSession):
    """A unique crop, location-text scope and source, without touching global records."""
    from app.models.crop_category import CropCategory

    marker = uuid.uuid4().hex
    crop = CropCategory(name=f"Mandi fixture {marker}", slug=f"mandi-fixture-{marker}")
    isolated_test_session.add(crop)
    await isolated_test_session.commit()
    return {"crop_id": str(crop.id), "slug": crop.slug, "state": f"Test state {marker}",
            "district": f"Test district {marker}", "source": f"test-source-{marker}"}


@pytest.fixture
async def farmer_auth(client: AsyncClient, seeded_db):
    _, categories = seeded_db
    # seed_categories returns the entire catalogue, sorted by display name.
    # Imported mandi-only commodities are intentionally not listing categories.
    # Use an explicit seeded marketplace crop, independent of catalogue ordering.
    wheat = next((category for category in categories if category.slug == "wheat"), None)
    assert wheat is not None and not wheat.mandi_only, "Expected marketplace-enabled wheat category"
    email = f"farmer-{uuid.uuid4().hex[:8]}@example.com"
    password = "securepass123"
    token = await _verified_login(client, email, password)
    headers = {"Authorization": f"Bearer {token}"}
    return {
        "headers": headers,
        "email": email,
        "password": password,
        "categories": categories,
        "category_id": str(wheat.id),
    }


@pytest.fixture
async def second_farmer_auth(client: AsyncClient):
    """A second, unrelated farmer for ownership tests."""

    email = f"farmer-{uuid.uuid4().hex[:8]}@example.com"
    token = await _verified_login(client, email, "securepass123")
    return {"headers": {"Authorization": f"Bearer {token}"}, "email": email}


@pytest.fixture
async def buyer_auth(client: AsyncClient):
    email = f"buyer-{uuid.uuid4().hex[:8]}@example.com"
    password = "securepass123"
    _memory_sender.messages.clear()
    response = await client.post(
        "/api/v1/auth/register/buyer",
        json={"email": email, "password": password, "display_name": "Test Buyer"},
    )
    assert response.status_code == 202
    match = re.search(r"[#?&]token=([A-Za-z0-9_-]+)", _memory_sender.messages[0].text)
    assert match is not None
    assert (await client.post(
        "/api/v1/auth/email/verification/confirm", json={"token": match.group(1)}
    )).status_code == 204
    login = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    token = login.json()["access_token"]
    return {"headers": {"Authorization": f"Bearer {token}"}, "email": email, "password": password}
