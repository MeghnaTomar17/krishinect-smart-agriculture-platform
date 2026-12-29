"""Snapshot qualification tests using synthetic records only; no database/network."""

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import SecretStr

from app.services.mandi_daily_sync import SyncFailure, SyncUnavailable, fetch_snapshot, synchronize


def settings(**overrides):
    values = dict(MANDI_SYNC_ENABLED=True, MANDI_OGD_API_KEY=SecretStr("fake-fixture-key"),
                  MANDI_SYNC_TRANSPORT="curl", MANDI_SYNC_MAX_ROWS=2000,
                  MANDI_SYNC_MAX_REQUESTS=4, MANDI_SYNC_PAGE_DELAY_SECONDS=2)
    return SimpleNamespace(**(values | overrides))


def row(index):
    return dict(state="Fixture", district="Fixture", market=f"Market {index}", commodity="Wheat",
                variety="Fixture", grade="FAQ", arrival_date="01/12/2025",
                min_price="100", modal_price="200", max_price="300")


def page(offset, size, *, total=501, stamp="2025-12-01T00:00:00Z", headers=None, records=None):
    records = records if records is not None else [row(i) for i in range(offset, min(offset + size, total))]
    body = dict(status="ok", total=total, count=len(records), offset=offset, updated_date=stamp, records=records)
    return 200, "application/json", json.dumps(body).encode(), headers or {}


@pytest.mark.asyncio
async def test_complete_snapshot_and_conservative_limit():
    calls = []
    def fetch(key, offset, size):
        calls.append((offset, size))
        return page(offset, size, headers={"X-RateLimit-Limit": "2", "X-RateLimit-Remaining": "1" if offset == 0 else "0"})
    sleep = AsyncMock()
    content, count, stamp = await fetch_snapshot(settings(), fetch=fetch, sleep=sleep)
    assert count == 501 and len(content.splitlines()) == 502
    assert stamp.isoformat() == "2025-12-01T00:00:00+00:00"
    assert calls == [(0, 500), (500, 500)]
    sleep.assert_awaited_once_with(2)


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["quota", "changed_total", "changed_stamp", "duplicate", "short", "invalid", "rate_limit"])
async def test_incomplete_or_invalid_snapshot_never_returns_content(fault):
    calls = []
    def fetch(key, offset, size):
        calls.append(offset)
        if fault == "quota":
            return page(offset, size, headers={"X-RateLimit-Limit": "100", "X-RateLimit-Remaining": "0"})
        if fault == "rate_limit":
            return 429, "application/json", b"{}", {"Retry-After": "90000"}
        if offset == 0:
            return page(offset, size)
        if fault == "changed_total":
            return page(offset, size, total=502)
        if fault == "changed_stamp":
            return page(offset, size, stamp="2025-12-02T00:00:00Z")
        if fault == "duplicate":
            return page(offset, size, records=[row(0)])
        if fault == "short":
            return page(offset, size, records=[])
        return page(offset, size, records=[row(500) | {"modal_price": "bad"}])
    with pytest.raises(SyncFailure) as exc:
        await fetch_snapshot(settings(), fetch=fetch, sleep=AsyncMock())
    if fault in {"quota", "rate_limit"}:
        assert calls == [0] and exc.value.retry_after >= 86400
    else:
        assert calls == [0, 500]


@pytest.mark.asyncio
@pytest.mark.parametrize("headers", [
    {"X-RateLimit-Limit": "-1", "X-RateLimit-Remaining": "0"},
    {"RateLimit-Limit": "undefined", "RateLimit-Remaining": "0"},
    {"X-RateLimit-Remaining": "0"},
    {"RateLimit-Limit": "100", "RateLimit-Remaining": "99", "X-RateLimit-Limit": "-1", "X-RateLimit-Remaining": "0"},
])
async def test_ambiguous_quota_does_not_block_complete_snapshot(headers):
    calls = []
    def fetch(key, offset, size):
        calls.append(offset)
        return page(offset, size, headers=headers)
    content, count, _ = await fetch_snapshot(settings(), fetch=fetch, sleep=AsyncMock())
    assert count == 501 and len(content.splitlines()) == 502
    assert calls == [0, 500]


@pytest.mark.asyncio
@pytest.mark.parametrize("headers", [
    {"RateLimit-Limit": "100", "RateLimit-Remaining": "0", "X-RateLimit-Limit": "-1", "X-RateLimit-Remaining": "0"},
    {"X-RateLimit-Limit": "1"},
    {"RateLimit-Limit": "0"},
])
async def test_defined_quota_still_blocks_incomplete_snapshot(headers):
    calls = []
    def fetch(key, offset, size):
        calls.append(offset)
        return page(offset, size, headers=headers)
    with pytest.raises(SyncFailure, match="insufficient remaining quota") as exc:
        await fetch_snapshot(settings(), fetch=fetch, sleep=AsyncMock())
    assert calls == [0] and exc.value.retry_after >= 86400


@pytest.mark.asyncio
@pytest.mark.parametrize("rejection", [429, 401, 403, "provider_error", "retry_after"])
async def test_ambiguous_headers_never_override_provider_rejection(rejection):
    calls = []
    ambiguous = {"X-RateLimit-Limit": "-1", "X-RateLimit-Remaining": "0"}
    def fetch(key, offset, size):
        calls.append(offset)
        if offset == 0:
            return page(offset, size, headers=ambiguous)
        if rejection == "provider_error":
            return 200, "application/json", b'{"status":"error","message":"Quota exceeded"}', ambiguous
        if rejection == "retry_after":
            return page(offset, size, headers=ambiguous | {"Retry-After": "90000"})
        return rejection, "application/json", b"{}", ambiguous
    with pytest.raises(SyncFailure) as exc:
        await fetch_snapshot(settings(), fetch=fetch, sleep=AsyncMock())
    assert calls == [0, 500]
    if rejection in {429, "retry_after"}:
        assert exc.value.retry_after >= 86400


@pytest.mark.asyncio
async def test_disabled_gate_prevents_database_access():
    def forbidden():
        raise AssertionError("No database access allowed")
    with pytest.raises(SyncUnavailable):
        await synchronize(settings(MANDI_SYNC_ENABLED=False), session_factory=forbidden)


@pytest.mark.asyncio
async def test_busy_lock_blocks_provider_and_audit():
    session = AsyncMock()
    session.__aenter__.return_value = session
    session.scalar.return_value = False
    calls = []
    def factory():
        calls.append(1)
        return session
    def forbidden(*args):
        raise AssertionError("No provider request allowed")
    with pytest.raises(SyncUnavailable, match="running"):
        await synchronize(settings(), session_factory=factory, fetch=forbidden)
    assert calls == [1]
    session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_request_budget_aborts_after_first_page():
    calls = []
    def fetch(key, offset, size):
        calls.append(offset)
        return page(offset, size, total=1501)
    with pytest.raises(SyncFailure, match="budget"):
        await fetch_snapshot(settings(MANDI_SYNC_MAX_REQUESTS=2), fetch=fetch, sleep=AsyncMock())
    assert calls == [0]
