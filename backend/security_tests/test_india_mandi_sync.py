"""Synthetic provider-contract tests; no live provider requests or database access."""
import json
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.services import india_mandi_sync as india
from app.services.mandi_daily_sync import synchronize, SyncUnavailable


def config(**kwargs):
    return SimpleNamespace(**(dict(MANDI_SYNC_MAX_ROWS=20000, MANDI_INDIA_API_MAX_REQUESTS=200,
                                   MANDI_INDIA_API_DELAY_SECONDS=2, MANDI_SYNC_ENABLED=True,
                                   MANDI_SYNC_PROVIDER="india_api", MANDI_INDIA_API_QUALIFIED=False) | kwargs))


def fixture():
    # Tiny page cap lets a deterministic fixture exercise all three hierarchy levels.
    day = date.today().isoformat()
    rows = [
        dict(state="Tamil Nadu", district="A", market="One", commodity=c, variety="V", grade="FAQ",
             date=day, min_price=100, modal_price=200, max_price=300)
        for c in ["Wheat", "Rice"]
    ] + [
        dict(state="Tamil Nadu", district="A", market="Two", commodity="Wheat", variety="V", grade="FAQ",
             date=day, min_price=100, modal_price=200, max_price=300),
        dict(state="Tamil Nadu", district="B", market="Three", commodity="Rice", variety="V", grade="FAQ",
             date=day, min_price=100, modal_price=200, max_price=300),
        dict(state="Haryana", district="C", market="Four", commodity="Rice", variety="V", grade="FAQ",
             date=day, min_price=100, modal_price=200, max_price=300),
    ]
    # Opening sample contains both markets; truncated state sample has only district A.
    rows[1], rows[2] = rows[2], rows[1]
    source = dict(url="https://data.gov.in/resource/test", licence="Government Open Data License - India",
                  attribution="AGMARKNET", version="abcdef", retrieved=day+"T00:00:00Z")
    states = [{"name": n} for n in ["Tamil Nadu", "Haryana"] + [f"Fixture {i}" for i in range(34)]]
    calls = []

    def fetch(path, params):
        calls.append((path, params))
        if path == "/v1/states":
            data, total = states, len(states)
        elif path == "/v1/lgd/states":
            data, total = [{"name": "Tamil Nadu", "code": 33}], 1
        elif path == "/v1/lgd/districts":
            data, total = [{"name": "A"}, {"name": "B"}], 2
        elif path == "/v1/mandi/commodities":
            data, total = [{"commodity": "Rice"}, {"commodity": "Wheat"}], 2
        else:
            relevant = [r for r in rows if all(r[k] == v for k, v in params.items() if k != "limit")]
            data, total = relevant[:params["limit"]], len(relevant)
        return 200, "application/json", json.dumps({"data": data, "meta": {"total": total, "source": source}}).encode(), {
            "RateLimit-Limit": "600", "RateLimit-Remaining": str(600-len(calls)), "RateLimit-Reset": "60"}
    return fetch, calls


@pytest.mark.asyncio
async def test_hierarchy_complete(monkeypatch):
    monkeypatch.setattr(india, "PAGE", 2)
    fetch, calls = fixture()
    evidence = {}
    data, total, _, metadata = await india.snapshot(config(), fetch=fetch, sleep=AsyncMock(), diagnostics=evidence)
    assert total == evidence["distinct_records"] == 5
    assert len(data.splitlines()) == 6
    assert evidence["partitions"] == {"state": 36, "district": 1, "market": 2, "commodity": 2}
    assert evidence["recovery_overlaps"] == 3
    assert any(r["expected"] == 4 and r["recovered"] == 3 for r in evidence["reconciliation"])
    assert not any(path.startswith("/v1/lgd/") for path, _ in calls)
    assert evidence["requests"] == len(calls)
    assert metadata[3] == "abcdef"
    assert evidence["states"] == 2 and evidence["districts"] == 3
    assert evidence["rate_headers"][-1]["remaining"] == 600-len(calls)


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["version", "wrong_state", "total", "duplicate", "quota", "http429", "budget", "closing", "missing_headers", "market_overlap"])
async def test_fail_closed(monkeypatch, fault):
    monkeypatch.setattr(india, "PAGE", 2)
    normal, calls = fixture()

    def fetch(path, params):
        status, kind, body, headers = normal(path, params)
        b = json.loads(body)
        if len(calls) == 1:
            if fault == "quota":
                headers["RateLimit-Remaining"] = "0"
            if fault == "http429":
                status = 429
            if fault == "missing_headers":
                headers = {}
        if path == "/v1/mandi" and "state" in params and b["data"]:
            if fault == "version":
                b["meta"]["source"]["version"] = "different"
            if fault == "wrong_state":
                b["data"][0]["state"] = "wrong"
            if fault == "total":
                b["meta"]["total"] = 1
            if fault == "duplicate" and len(b["data"]) > 1:
                b["data"][1] = b["data"][0]
            if fault == "market_overlap" and "market" in params:
                b["data"][0]["market"] = "Wrong"
        if fault == "closing" and path == "/v1/mandi" and "date" in params and "state" not in params:
            b["data"][0]["modal_price"] = 201
        return status, kind, json.dumps(b).encode(), headers

    with pytest.raises(india.IndiaFailure):
        await india.snapshot(config(**({"MANDI_INDIA_API_MAX_REQUESTS": 1} if fault == "budget" else {})),
                             fetch=fetch, sleep=AsyncMock())
    if fault in {"quota", "http429", "budget", "missing_headers"}:
        assert len(calls) == 1


@pytest.mark.asyncio
async def test_unqualified_selection_never_opens_database():
    def forbidden():
        raise AssertionError("database not permitted")
    with pytest.raises(SyncUnavailable, match="not qualified"):
        await synchronize(config(), session_factory=forbidden)


@pytest.mark.asyncio
@pytest.mark.parametrize("failure,allowed", [
    ("Provider reported insufficient remaining quota for a complete snapshot", True),
    ("Provider rate limit or retry-after; no further requests", False),
    ("Provider returned HTTP 403", False),
])
async def test_secondary_preserves_official_cooldown(failure, allowed):
    from datetime import datetime, timedelta, timezone
    from app.services.mandi_daily_sync import sync_status
    now = datetime.now(timezone.utc)
    start = SimpleNamespace(target_id="fixture", created_at=now)
    failed = SimpleNamespace(reason=json.dumps({"message": failure, "retry_at": (now+timedelta(days=1)).isoformat()}))
    db = AsyncMock()
    # India has no events; the official attempt and failure remain untouched.
    db.scalar.side_effect = [None, None, start, None, failed]
    status = await sync_status(db, config(MANDI_INDIA_API_QUALIFIED=True))
    assert status.provider == "india_api" and status.can_attempt is allowed
    assert status.next_attempt_at is None if allowed else status.next_attempt_at > now


@pytest.mark.asyncio
async def test_wrong_explicit_price_unit():
    fetch, _ = fixture()
    def wrong_unit(path, params):
        status, kind, body, headers = fetch(path, params)
        b = json.loads(body)
        if path == "/v1/mandi":
            b["data"][0]["unit"] = "kg"
        return status, kind, json.dumps(b).encode(), headers
    with pytest.raises(india.IndiaFailure, match="price unit"):
        await india.snapshot(config(), fetch=wrong_unit, sleep=AsyncMock())


@pytest.mark.asyncio
@pytest.mark.parametrize("fail", [False, True])
async def test_india_selected_sync_atomic_path(monkeypatch, fail):
    from uuid import uuid4
    from app.services import mandi_daily_sync as daily

    db, audit = AsyncMock(), AsyncMock()
    db.__aenter__.return_value = db
    audit.__aenter__.return_value = audit
    db.scalar.return_value = True
    factory = iter([db, audit, audit]).__next__
    status = SimpleNamespace(next_attempt_at=None)
    monkeypatch.setattr(daily, "sync_status", AsyncMock(return_value=status))
    from datetime import datetime, timezone

    async def retrieve(settings, *, diagnostics, geography_hints):
        if fail:
            raise india.IndiaFailure("India API partition count or parent records did not reconcile")
        diagnostics["requests"] = 42
        return b"qualified csv", 5, datetime.now(timezone.utc), (
            "https://data.gov.in/resource/test", "Government Open Data License - India",
            "AGMARKNET", "quoted-version", "2026-12-29T00:00:00Z")
    monkeypatch.setattr(daily, "india_snapshot", retrieve)
    monkeypatch.setattr(daily, "prior_reporting_geography", AsyncMock(return_value=[]))
    importer = AsyncMock(return_value=SimpleNamespace(id=uuid4(), inserted_count=5, updated_count=0,
                                                       unchanged_count=0, rejected_count=0))
    monkeypatch.setattr(daily, "import_prices", importer)
    monkeypatch.setattr(daily, "fetch_snapshot", AsyncMock(side_effect=AssertionError("No OGD requests")))
    db.add = __import__("unittest.mock", fromlist=["Mock"]).Mock()
    audit.add = __import__("unittest.mock", fromlist=["Mock"]).Mock()
    if fail:
        with pytest.raises(daily.SyncFailure, match="partition count"):
            await daily.synchronize(config(MANDI_INDIA_API_QUALIFIED=True), session_factory=factory)
        importer.assert_not_awaited()
        db.rollback.assert_awaited_once()
        db.commit.assert_not_awaited()
        assert audit.add.call_args.args[0].target_type == daily.INDIA_TARGET
    else:
        await daily.synchronize(config(MANDI_INDIA_API_QUALIFIED=True), session_factory=factory)
        assert importer.await_args.kwargs["source"] == daily.SOURCE
        assert importer.await_args.kwargs["commit"] is False and importer.await_args.kwargs["strict"] is True
        assert "api.dharun.dev" in importer.await_args.kwargs["reference"]
        db.commit.assert_awaited_once()
        event = db.add.call_args.args[0]
        assert event.target_type == daily.INDIA_TARGET
        assert json.loads(event.reason)["version"] == "quoted-version"


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["summary_version", "summary_missing", "missing_rows", "conflicting_overlap", "wrong_commodity"])
async def test_commodity_recovery_fails_closed(monkeypatch, fault):
    monkeypatch.setattr(india, "PAGE", 2)
    normal, calls = fixture()
    evidence = {}

    def fetch(path, params):
        status, kind, raw, headers = normal(path, params)
        b = json.loads(raw)
        if path == "/v1/mandi/commodities" and "state" in params:
            if fault == "summary_version":
                b["meta"]["source"]["version"] = "changed"
            if fault == "summary_missing":
                b["data"] = [{"commodity": "Wheat"}]
                b["meta"]["total"] = 1
        if path == "/v1/mandi" and "commodity" in params:
            if fault == "missing_rows" and params["commodity"] == "Rice":
                b["data"] = b["data"][:1]
                b["meta"]["total"] = 1
            if fault == "conflicting_overlap" and params["commodity"] == "Rice":
                b["data"][0]["modal_price"] = 201
            if fault == "wrong_commodity" and b["data"]:
                b["data"][0]["commodity"] = "Unexpected"
        return status, kind, json.dumps(b).encode(), headers

    with pytest.raises(india.IndiaFailure):
        await india.snapshot(config(), fetch=fetch, sleep=AsyncMock(), diagnostics=evidence)
    assert evidence["last_request"]["path"] in {"/v1/mandi/commodities", "/v1/mandi"}
    assert any(r["expected"] == 4 and r["recovered"] == 3 for r in evidence["reconciliation"])


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", [None, "production", "wrong_target", "no_optin", "actual_server", "quota_cooldown", "restriction", "ambiguous_attempt", "wrong_reason", "retry_at", "timeout_failure"])
async def test_one_disposable_reconciliation_retry(monkeypatch, fault):
    from datetime import datetime, timedelta
    from unittest.mock import Mock
    from uuid import uuid4
    from app.services import mandi_daily_sync as daily
    raw = "postgresql+asyncpg://krishinect_test:fixture@127.0.0.1:55433/krishinect_test_disposable"
    if fault == "wrong_target":
        raw = raw.replace("55433", "5432")
    monkeypatch.setenv("TEST_DATABASE_URL", raw)
    monkeypatch.setenv("KRISHINECT_ALLOW_TEST_DB_MUTATION", "0" if fault == "no_optin" else "1")
    monkeypatch.setenv("KRISHINECT_TEST_DB_DISPOSABLE", "YES")
    settings = config(APP_ENV="production" if fault == "production" else "test", DATABASE_URL=raw,
                      MANDI_INDIA_API_QUALIFIED=True)
    now = datetime.now(daily.IST)
    tomorrow = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    status = SimpleNamespace(enabled=True, can_attempt=False, status="failed", last_attempt_at=now,
                             next_attempt_at=tomorrow + (timedelta(days=1) if fault == "quota_cooldown" else timedelta()),
                             failure_message="Official provider restriction or unresolved attempt; secondary blocked" if fault == "restriction" else "India API time budget exceeded" if fault == "timeout_failure" else daily.RECONCILIATION_FAILURE)
    start = SimpleNamespace(reason="Other attempt" if fault == "wrong_reason" else daily.OWNER_ACCEPTANCE_REASON,
                            created_at=now, target_id=uuid4())
    identity = Mock()
    identity.one.return_value = ("krishinect_test_disposable", "krishinect_test", "127.0.0.1", 5432 if fault == "actual_server" else 55433, "18.4", "3.6.2")
    started = Mock()
    started.scalars.return_value.all.return_value = [start, start] if fault == "ambiguous_attempt" else [start]
    db = AsyncMock()
    db.execute.side_effect = [identity, started]
    db.scalar.return_value = SimpleNamespace(reason=json.dumps({"message": status.failure_message,
                                        "retry_at": tomorrow.isoformat() if fault == "retry_at" else None}))
    assert (await daily.disposable_reconciliation_retry_allowed(db, settings, status)) is (fault is None or fault == "timeout_failure")


@pytest.mark.asyncio
async def test_prior_reporting_district_hint_avoids_commodity_recovery(monkeypatch):
    monkeypatch.setattr(india, "PAGE", 2)
    fetch, calls = fixture()
    evidence = {}
    _, count, _, _ = await india.snapshot(config(), fetch=fetch, sleep=AsyncMock(), diagnostics=evidence,
                                         geography_hints=[("Tamil Nadu", "B")])
    assert count == 5
    assert evidence["partitions"]["commodity"] == 0
    assert evidence["partitions"]["district"] == 2


@pytest.mark.asyncio
async def test_prior_alias_recovers_exact_state_rows(monkeypatch):
    monkeypatch.setattr(india, "PAGE", 2)
    normal, calls = fixture()
    def fetch(path, params):
        # Catalogue spelling differs from the raw reporting label.
        if path == "/v1/mandi" and params.get("state") == "Haryana":
            status, kind, raw, headers = normal(path, params)
            b = json.loads(raw)
            b["data"] = []
            b["meta"]["total"] = 0
            return status, kind, json.dumps(b).encode(), headers
        return normal(path, params)
    # Existing fixture uses exact matching; exercise aliases with a separate
    # explicit reporting label for a catalogue state, preserving source IDs.
    monkeypatch.setitem(india.ALIASES, "harayana", "haryana")
    def alias_fetch(path, params):
        if path == "/v1/mandi" and params.get("state") == "Harayana":
            status, kind, raw, headers = normal(path, dict(params, state="Haryana"))
            return status, kind, raw, headers
        return fetch(path, params)
    _, count, _, _ = await india.snapshot(config(), fetch=alias_fetch, sleep=AsyncMock(),
                                         geography_hints=[("Harayana", "C")])
    assert count == 5
