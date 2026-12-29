"""Offline checks for the functional sprint; source data here is synthetic test material only."""
import csv
import io
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
import uuid

import httpx
import pytest
from pydantic import ValidationError
from sqlalchemy.dialects import postgresql

from app.schemas.admin import KnowledgeDocumentWrite
from app.core.constants import UserRole
from app.core.dependencies import get_current_user, get_db
from app.services import observation_map
from app.services.agmarknet_sync import normalize_records, read_export, fetch_records
from app.services.knowledge_bundle import load_bundle
from app.services.knowledge_service import split_document
from app.services.mandi_import import ImportFormatError, parse_row
from app.services.weather_provider import OpenMeteoProvider, WeatherProviderError
from app.services.weather_service import MemoryWeatherCache
from security_tests.async_helpers import run_immediate


def record(**changes):
    return dict(state="Fixture", district="District", market="Market", commodity="Wheat", variety="A", grade="FAQ", arrival_date="01/12/2025", min_price="100", modal_price="150", max_price="200") | changes


def test_source_export_preserves_grades_dates_and_no_coordinates():
    content = normalize_records([record(), record(grade="Other")], "quintal")
    rows = list(csv.DictReader(io.StringIO(content.decode())))
    parsed = [parse_row(row) for row in rows]
    assert parsed[0]["price_date"].isoformat() == "2025-12-01"
    assert parsed[0]["market_key"] == parsed[1]["market_key"]
    assert parsed[0]["variety"] != parsed[1]["variety"]
    assert all(row["location"] is None for row in parsed)
    assert parsed[0]["commodity"] == "wheat"


def test_source_conflict_and_missing_prices_are_not_filled():
    with pytest.raises(ImportFormatError, match="Conflicting"):
        normalize_records([record(), record(modal_price="160")], "quintal")
    row = next(csv.DictReader(io.StringIO(normalize_records([record(min_price=None)], "quintal").decode())))
    with pytest.raises(ValueError, match="missing"):
        parse_row(row)
    with pytest.raises(ImportFormatError):
        read_export(b"not,source\n1,2\n", "quintal")


def test_api_error_is_redacted_and_oversized_result_not_imported():
    client = MagicMock()
    response = MagicMock()
    response.raise_for_status.side_effect = httpx.ConnectError("secret should not escape")
    client.get = AsyncMock(return_value=response)
    with pytest.raises(ImportFormatError, match="unavailable") as error:
        run_immediate(fetch_records(client, "secret", limit=100))
    assert "secret" not in str(error.value)
    response.raise_for_status.side_effect = None
    response.json.return_value = {"records": [record()], "total": 101}
    with pytest.raises(ImportFormatError, match="exceeds limit"):
        run_immediate(fetch_records(client, "secret", limit=100))


@pytest.mark.parametrize("code,calls", [(503, 2), (429, 1), (400, 1)])
def test_weather_retry_is_bounded_and_does_not_retry_quota(code, calls):
    request = httpx.Request("GET", OpenMeteoProvider.endpoint)
    failure = httpx.Response(code, request=request)
    client = MagicMock(get=AsyncMock(return_value=failure))
    with pytest.raises(WeatherProviderError):
        run_immediate(OpenMeteoProvider(8, client).fetch(23, 77, 7))
    assert client.get.await_count == calls


def test_weather_cache_has_hard_entry_cap():
    cache = MemoryWeatherCache(max_entries=1)
    run_immediate(cache.set((1, 2, 7), {"one": True}, 10, 10))
    run_immediate(cache.set((3, 4, 7), {"two": True}, 10, 10))
    assert run_immediate(cache.get((1, 2, 7))) == (None, False)


def test_bundle_is_valid_and_chunks_bounded():
    bundle = load_bundle(Path(__file__).resolve().parents[1] / "knowledge" / "starter_corpus.json")
    assert len(bundle) == 15
    assert sum(doc.category == "government-scheme" for doc in bundle) == 7
    assert all(doc.verified_on is not None for doc in bundle)
    assert all(doc.url.startswith("https://") and doc.permissions_confirmed for doc in bundle)
    assert all(len(content) <= 1200 for _, content in split_document("# Heading\n\n" + "word " * 1000))
    with pytest.raises(ValidationError):
        KnowledgeDocumentWrite(source_key="ref", title="Title", publisher="Publisher", licence="Licence", text="Text", reason="reason", permissions_confirmed=False)
    with pytest.raises(ValidationError):
        KnowledgeDocumentWrite(source_key="ref", title="Title", publisher="Publisher", licence="Licence", text="Text", reason="reason", permissions_confirmed=True, url="javascript:alert(1)")


def test_observation_map_queries_are_bounded_and_owner_scoped(monkeypatch):
    farmer = SimpleNamespace(id=uuid.uuid4())
    field_id = uuid.uuid4()
    monkeypatch.setattr(observation_map, "get_farmer_for_user", AsyncMock(return_value=farmer))
    check = AsyncMock()
    monkeypatch.setattr(observation_map, "get_owned_field", check)
    rows = MagicMock()
    rows.scalars.return_value.all.return_value = []
    db = MagicMock(scalar=AsyncMock(return_value=0), execute=AsyncMock(return_value=rows))
    result = run_immediate(observation_map.list_observations(db, SimpleNamespace(), field_id, 2, 100))
    check.assert_awaited_once_with(db, farmer, field_id)
    assert result.items == []
    query = db.execute.await_args.args[0].compile(dialect=postgresql.dialect())
    assert "prediction_records.farmer_id" in str(query) and "prediction_records.field_id" in str(query)
    assert all(token in str(query) for token in ("CASE WHEN", "jsonb_typeof", "LIMIT", "OFFSET"))
    assert farmer.id in query.params.values() and field_id in query.params.values() and "M03" in query.params.values()


@pytest.mark.asyncio
@pytest.mark.parametrize("role", [UserRole.FARMER, UserRole.BUYER])
async def test_admin_data_mutations_are_role_restricted(role, monkeypatch):
    from app.main import app
    from app.routers import admin
    ingest = AsyncMock()
    imported = AsyncMock()
    monkeypatch.setattr(admin.knowledge_service, "ingest", ingest)
    monkeypatch.setattr(admin, "import_prices", imported)
    app.dependency_overrides[get_db] = lambda: MagicMock()
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=uuid.uuid4(), role=role)
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            source = await client.post("/api/v1/admin/knowledge", json=dict(source_key="fixture",title="Fixture",publisher="Fixture",licence="Fixture",text="Fixture",reason="test permission",permissions_confirmed=True))
            market = await client.post("/api/v1/admin/market-data/import", json=dict(csv_text="fixture",unit="quintal",reason="test permission",permissions_confirmed=True))
            category = await client.post("/api/v1/admin/categories", json=dict(name="Fixture",slug="fixture",reason="test permission"))
        assert source.status_code == market.status_code == category.status_code == 403
        ingest.assert_not_awaited(); imported.assert_not_awaited()
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_current_user, None)


@pytest.mark.asyncio
async def test_admin_import_attestation_and_map_roles(monkeypatch):
    from app.main import app
    from app.routers import admin, maps
    import_service = AsyncMock()
    map_query = AsyncMock()
    monkeypatch.setattr(admin, "import_prices", import_service)
    monkeypatch.setattr(maps, "list_observations", map_query)
    app.dependency_overrides[get_db] = lambda: MagicMock()
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=uuid.uuid4(), role=UserRole.ADMIN)
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            assert (await client.post("/api/v1/admin/market-data/import", json=dict(csv_text="fixture",unit="quintal",reason="test permission",permissions_confirmed=False))).status_code == 422
            assert (await client.get("/api/v1/maps/disease-observations")).status_code == 403
        import_service.assert_not_awaited(); map_query.assert_not_awaited()
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_current_user, None)
