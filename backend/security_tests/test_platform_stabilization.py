"""Regression checks for post-merge provenance, unit safety and save feedback."""
import uuid
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException, Response
from sqlalchemy import select
from sqlalchemy.dialects import postgresql

from app.models.mandi_price import MandiPrice
from app.schemas.crop import ListingSortField
from app.schemas.mandi import MandiRecordProvenance
from app.services import mandi_service, prediction_history
from app.services.crop_service import _comparison_unit
from security_tests.async_helpers import run_immediate


def test_production_mandi_requires_traceable_non_demo_import(monkeypatch):
    monkeypatch.setattr(mandi_service, "get_settings", lambda: SimpleNamespace(APP_ENV="production"))
    sql = str(select(MandiPrice).where(*mandi_service._public_rows()).compile(dialect=postgresql.dialect()))
    assert "mandi_prices.source IS NOT NULL" in sql
    assert "mandi_prices.market_id IS NOT NULL" in sql
    assert "mandi_import_runs.finished_at IS NOT NULL" in sql
    assert "mandi_import_runs.source = mandi_prices.source" in sql
    assert "mandi_markets.source = mandi_prices.source" in sql


def test_market_identity_distinguishes_same_name_and_source():
    base = dict(crop_id=uuid.uuid4(), source="fixture", variety="A", unit="kg",
                state="Delhi", district="Delhi", mandi_name="Same")
    first = SimpleNamespace(**base, market_id=uuid.uuid4())
    second = SimpleNamespace(**base, market_id=uuid.uuid4())
    assert mandi_service._series_key(first) != mandi_service._series_key(second)
    sql = str(select(MandiPrice).where(*mandi_service._same_series(first)).compile(dialect=postgresql.dialect()))
    assert "mandi_prices.market_id IS NOT DISTINCT FROM" in sql
    assert MandiRecordProvenance(price_date=date.today()-timedelta(days=8)).is_stale


@pytest.mark.parametrize("sort,bounds", [(ListingSortField.PRICE, ()), (ListingSortField.CREATED_AT, (0,))])
def test_comparison_requires_unit(sort, bounds):
    with pytest.raises(HTTPException) as error:
        _comparison_unit(None, sort, *bounds)
    assert error.value.status_code == 422
    assert _comparison_unit(" KG ", sort, *bounds) == "kg"


def test_prediction_history_archived_during_inference(monkeypatch):
    farmer = SimpleNamespace(id=uuid.uuid4())
    monkeypatch.setattr(prediction_history, "get_farmer_for_user", AsyncMock(return_value=farmer))
    lookup = AsyncMock(side_effect=HTTPException(status_code=409))
    monkeypatch.setattr(prediction_history, "get_owned_field", lookup)
    db = MagicMock()
    db.rollback = AsyncMock()
    response = Response()
    field_id = uuid.uuid4()
    run_immediate(prediction_history.record_prediction(
        db, SimpleNamespace(id=uuid.uuid4()), prediction_history.PredictionLink(field_id),
        prediction_history.CROP_RECOMMENDATION, MagicMock(), MagicMock(), response,
    ))
    lookup.assert_awaited_once_with(db, farmer, field_id, lock=True, writable=True)
    db.add.assert_not_called()
    db.rollback.assert_awaited_once()
    assert response.headers["X-Prediction-History-Status"] == "not_saved"
    assert "X-Prediction-Record-Id" not in response.headers


def test_prediction_history_commit_failure_returns_not_saved():
    db = MagicMock()
    db.scalar = AsyncMock(return_value=uuid.uuid4())
    db.commit = AsyncMock(side_effect=RuntimeError("simulated storage failure"))
    db.rollback = AsyncMock()
    request, result = MagicMock(), MagicMock()
    request.model_dump.return_value = {}
    result.model_dump.return_value = {"model_version": "test", "confidence": .8}
    response = Response()
    run_immediate(prediction_history.record_prediction(
        db, SimpleNamespace(id=uuid.uuid4()), prediction_history.PredictionLink(),
        prediction_history.CROP_RECOMMENDATION, request, result, response,
    ))
    db.commit.assert_awaited_once()
    db.rollback.assert_awaited_once()
    assert response.headers["X-Prediction-History-Status"] == "not_saved"
    assert "X-Prediction-Record-Id" not in response.headers


def test_dashboard_and_nearby_queries_rank_and_filter_before_limiting(monkeypatch):
    monkeypatch.setattr(mandi_service, "get_settings", lambda: SimpleNamespace(APP_ENV="production"))
    db = MagicMock()
    result = MagicMock()
    result.scalars.return_value.unique.return_value.all.return_value = []
    result.all.return_value = []
    db.execute = AsyncMock(return_value=result)
    service = mandi_service.MandiService()
    assert run_immediate(service.get_dashboard_cards(db, state=None, limit=3)) == []
    assert run_immediate(service.nearby_markets(db, latitude=28, longitude=77, radius_km=20, crop_id=None, limit=5)) == []
    dashboard, nearby = [str(call.args[0].compile(dialect=postgresql.dialect())) for call in db.execute.await_args_list]
    assert "row_number() OVER (PARTITION BY" in dashboard
    assert "mandi_prices.market_id" in dashboard
    assert "mandi_import_runs.finished_at IS NOT NULL" in dashboard
    assert "ST_DWithin" in nearby and "mandi_import_runs.finished_at IS NOT NULL" in nearby


def test_mandi_location_filter_is_exact_case_insensitive_not_pattern():
    filters = mandi_service.MandiService()._build_filters(' Pune% ', ' NORTH_ ', None, None, None, None)
    compiled = select(MandiPrice).where(*filters).compile(dialect=postgresql.dialect())
    sql = str(compiled)
    assert 'lower(mandi_prices.state) =' in sql
    assert 'lower(mandi_prices.district) =' in sql
    assert 'ILIKE' not in sql
    assert set(compiled.params.values()) == {'pune%', 'north_'}
