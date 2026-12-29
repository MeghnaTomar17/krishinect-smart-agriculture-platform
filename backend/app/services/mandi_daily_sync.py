"""One bounded, audited AGMARKNET synchronization; no scheduler inside web workers."""

import argparse
import asyncio
import csv
import io
import json
import logging
import os
import time
import uuid
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import func, select, text
from sqlalchemy.engine import make_url

from app.core.config import get_settings
from app.core.database_safety import is_safe_test_database_configuration
from app.database.session import dispose_engine, get_session_maker
from app.models.governance import AdminAuditEvent
from app.schemas.mandi import MandiSyncStatus
from app.services.agmarknet_sync import LICENCE, REFERENCE, SOURCE, normalize_records
from app.services.mandi_import import ImportFormatError, import_prices, parse_row
from app.services.india_mandi_sync import BASE as INDIA_BASE, IndiaFailure, snapshot as india_snapshot
from app.services.ogd_transport import (
    ENDPOINT, MAX_PAGE_BYTES, RATE_HEADERS, CurlTransportError, client_options, curl_page, safe_transport_error,
)

IST = ZoneInfo("Asia/Kolkata")
PAGE_SIZE = 500
SNAPSHOT_SECONDS = 600
TARGET = "mandi_sync"
INDIA_TARGET = "mandi_sync_india_api"
RECONCILIATION_FAILURE = "India API partition count or parent records did not reconcile"
DISPOSABLE_INTERNAL_FAILURES = {RECONCILIATION_FAILURE, "India API time budget exceeded", "India API request budget exceeded"}
OWNER_ACCEPTANCE_REASON = "Owner-controlled India API disposable acceptance"
STARTED, SUCCEEDED, FAILED = ("mandi_sync_started", "mandi_sync_succeeded", "mandi_sync_failed")


class SyncFailure(ValueError):
    def __init__(self, message, retry_after=0):
        super().__init__(message)
        self.retry_after = retry_after


class SyncUnavailable(ValueError):
    pass


class OGDLogFilter(logging.Filter):
    def filter(self, record):
        # HTTPX INFO includes the full URL; omit only credentialed OGD messages.
        return "api.data.gov.in/resource/" not in record.getMessage().lower()


_ogd_filter = OGDLogFilter()


def httpx_page(key, offset, limit):
    logging.getLogger("httpx").addFilter(_ogd_filter)
    try:
        with httpx.Client(**client_options()) as client:
            with client.stream("GET", ENDPOINT, params={"api-key": key, "format": "json", "offset": offset, "limit": limit},
                               headers={"Accept": "application/json"}) as response:
                content = bytearray()
                for chunk in response.iter_bytes(chunk_size=65536):
                    content.extend(chunk)
                    if len(content) > MAX_PAGE_BYTES:
                        raise SyncFailure("Provider page exceeded size limit")
                headers = {name: response.headers[name] for name in RATE_HEADERS if name in response.headers}
                return response.status_code, response.headers.get("Content-Type", ""), content, headers
    except (httpx.HTTPError, OSError) as exc:
        raise SyncFailure(f"Provider transport failure: {safe_transport_error(exc)}") from None


def parse_page(response, offset, size):
    status, content_type, content, headers = response
    # Only bounded integral values are interpreted. -1 is not a quota promise.
    def header_number(name):
        value = str(headers.get(name, ""))
        return int(value) if len(value) <= 12 and value.isascii() and value.isdigit() else None

    retry_after = header_number("Retry-After") or 0
    if headers.get("Retry-After") and not retry_after:
        try:
            raw = headers["Retry-After"]
            try:
                until = datetime.fromisoformat(raw)
            except ValueError:
                until = parsedate_to_datetime(raw)
            retry_after = max(0, int((until - datetime.now(timezone.utc)).total_seconds()))
        except (ValueError, TypeError, OverflowError):
            retry_after = 86400
    if status == 429 or retry_after:
        raise SyncFailure("Provider rate limit or retry-after; no further requests", max(86400, retry_after))
    if status != 200:
        raise SyncFailure(f"Provider returned HTTP {status}")
    if content_type.split(";")[0].strip().lower() != "application/json":
        raise SyncFailure("Provider did not return JSON")
    try:
        body = json.loads(content)
        total, records = int(body["total"]), body["records"]
        stamp = datetime.fromisoformat(body["updated_date"].replace("Z", "+00:00"))
        if (body.get("status") != "ok" or stamp.tzinfo is None or not isinstance(records, list)
                or total <= offset or len(records) != min(size, total - offset)
                or int(body["count"]) != len(records) or int(body["offset"]) != offset
                or (body.get("resource_id") is not None and body["resource_id"] != ENDPOINT.rsplit("/", 1)[-1])):
            raise ValueError
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        raise SyncFailure("Provider snapshot metadata or page completeness invalid") from None
    remaining = []
    for prefix in ("RateLimit-", "X-RateLimit-"):
        limit = header_number(prefix + "Limit")
        if limit is None:
            # An undefined/negative limit has no reliable quota semantics.
            # Its paired remaining value (including zero) is not sufficient
            # evidence of exhaustion. This is unknown, never unlimited.
            continue
        # A defined finite limit still bounds the possible balance even when
        # Remaining is missing. Keep the strictest independently valid pair.
        remaining.append(max(0, limit - 1))
        balance = header_number(prefix + "Remaining")
        if balance is not None:
            remaining.append(balance)
    return records, total, stamp, min(remaining) if remaining else None


async def fetch_snapshot(settings, *, fetch=None, sleep=asyncio.sleep):
    key = settings.MANDI_OGD_API_KEY.get_secret_value().strip() if settings.MANDI_OGD_API_KEY else ""
    if not key:
        raise SyncFailure("Provider credential not configured")
    fetch = fetch or (curl_page if settings.MANDI_SYNC_TRANSPORT == "curl" else httpx_page)
    rows, total, stamp = [], None, None
    started = time.monotonic()
    for page in range(settings.MANDI_SYNC_MAX_REQUESTS):
        if time.monotonic() - started > SNAPSHOT_SECONDS:
            raise SyncFailure("Snapshot execution time budget exceeded")
        size = min(PAGE_SIZE, settings.MANDI_SYNC_MAX_ROWS - len(rows))
        if size <= 0:
            raise SyncFailure("Snapshot row budget exceeded")
        try:
            response = await asyncio.to_thread(fetch, key, len(rows), size)
        except CurlTransportError as exc:
            raise SyncFailure(str(exc)) from None
        records, reported, updated, remaining = parse_page(response, len(rows), size)
        if total is not None and (total != reported or stamp != updated):
            raise SyncFailure("Provider snapshot changed during retrieval")
        total, stamp = reported, updated
        if total > settings.MANDI_SYNC_MAX_ROWS or (total + PAGE_SIZE - 1) // PAGE_SIZE > settings.MANDI_SYNC_MAX_REQUESTS:
            raise SyncFailure("Provider snapshot exceeds configured request or row budget")
        rows.extend(records)
        if len(rows) == total:
            break
        needed = (total - len(rows) + PAGE_SIZE - 1) // PAGE_SIZE
        if remaining is not None and remaining < needed:
            raise SyncFailure("Provider reported insufficient remaining quota for a complete snapshot", 86400)
        if page + 1 >= settings.MANDI_SYNC_MAX_REQUESTS:
            raise SyncFailure("Snapshot request budget exceeded")
        await sleep(settings.MANDI_SYNC_PAGE_DELAY_SECONDS)
    if len(rows) != total or time.monotonic() - started > SNAPSHOT_SECONDS:
        raise SyncFailure("Snapshot incomplete or execution time budget exceeded")
    try:
        content = normalize_records(rows, "quintal")
        if len(content) > 32_000_000:
            raise ValueError
        identities = set()
        for raw in csv.DictReader(io.StringIO(content.decode("utf-8"))):
            row = parse_row(raw)
            if not row["district"]:
                raise ValueError
            identity = tuple(row[k] for k in ("market_key", "commodity", "variety", "unit", "price_date"))
            if identity in identities:
                raise ValueError
            identities.add(identity)
        if len(identities) != total:
            raise ValueError
    except (ValueError, TypeError, KeyError, ImportFormatError):
        raise SyncFailure("Snapshot contains invalid or duplicate observation identities") from None
    return content, total, stamp


def _provider(settings):
    return getattr(settings, "MANDI_SYNC_PROVIDER", "ogd")


def _enabled(settings):
    return bool(settings.MANDI_SYNC_ENABLED and (
        getattr(settings, "MANDI_INDIA_API_QUALIFIED", False) if _provider(settings) == "india_api"
        else settings.MANDI_OGD_API_KEY and settings.MANDI_OGD_API_KEY.get_secret_value().strip()
    ))


def _event(attempt, action, actor, reason, target=TARGET):
    return AdminAuditEvent(target_type=target, target_id=attempt, action=action, actor_id=actor,
                           reason=reason[:500], created_at=datetime.now(timezone.utc))


async def sync_status(db, settings=None, *, provider=None):
    settings = settings or get_settings()
    provider = provider or _provider(settings)
    target = INDIA_TARGET if provider == "india_api" else TARGET
    base = select(AdminAuditEvent).where(AdminAuditEvent.target_type == target)
    async def latest(action, attempt=None):
        stmt = base.where(AdminAuditEvent.action == action)
        if attempt is not None:
            stmt = stmt.where(AdminAuditEvent.target_id == attempt)
        return await db.scalar(stmt.order_by(AdminAuditEvent.created_at.desc(), AdminAuditEvent.id.desc()).limit(1))
    start, success = await latest(STARTED), await latest(SUCCEEDED)
    state, message, next_at = "not_run", None, None
    if start:
        failed = await latest(FAILED, start.target_id)
        completed = success and success.target_id == start.target_id
        now = datetime.now(timezone.utc)
        next_at = (start.created_at.astimezone(IST) + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        if failed:
            state = "failed"
            details = json.loads(failed.reason)
            message = details["message"]
            if details.get("retry_at"):
                next_at = max(next_at, datetime.fromisoformat(details["retry_at"]))
        elif completed:
            state = "succeeded"
        elif now - start.created_at > timedelta(seconds=max(1200, getattr(settings, "MANDI_INDIA_API_TIMEOUT_SECONDS", 1800) + 600) if provider == "india_api" else 1200):
            state, message = "interrupted", "Previous attempt did not record completion"
        else:
            state = "running"
    enabled = _enabled(settings)
    # Existing official cooldown is never cleared or rewritten. A separately
    # selected intermediary may run during the known internal quota-preflight
    # failure, not during an actual/ambiguous official provider restriction.
    if provider == "india_api":
        official = await sync_status(db, settings, provider="ogd")
        if (official.next_attempt_at and official.next_attempt_at > datetime.now(timezone.utc)
                and official.status != "succeeded"
                and official.failure_message != "Provider reported insufficient remaining quota for a complete snapshot"):
            next_at = max(filter(None, (next_at, official.next_attempt_at)))
            message = "Official provider restriction or unresolved attempt; secondary blocked"
    last_success_at = success.created_at if success else None
    can_attempt = enabled and state != "running" and (next_at is None or next_at <= datetime.now(timezone.utc))
    return MandiSyncStatus(provider=provider, enabled=enabled, can_attempt=can_attempt, status=state,
                           last_attempt_at=start.created_at if start else None,
                           last_success_at=last_success_at,
                           failure_message=message, next_attempt_at=next_at)


async def disposable_reconciliation_retry_allowed(db, settings, status):
    """Allow an explicit correction retry on the verified disposable DB.

    Internal daily-attempt policy only; no provider cooldown can be overridden.
    Check again inside the existing advisory lock before recording a new attempt.
    """
    raw = os.environ.get("TEST_DATABASE_URL")
    if (_provider(settings) != "india_api" or getattr(settings, "APP_ENV", None) != "test"
            or getattr(settings, "DATABASE_URL", None) != raw
            or not is_safe_test_database_configuration(test_database_url=raw, app_environment="test",
                mutation_opt_in=os.environ.get("KRISHINECT_ALLOW_TEST_DB_MUTATION"),
                disposable_acknowledgement=os.environ.get("KRISHINECT_TEST_DB_DISPOSABLE"))):
        return False
    url = make_url(raw)
    if (url.drivername, url.host, url.port, url.database, url.username, bool(url.password), bool(url.query)) != (
        "postgresql+asyncpg", "127.0.0.1", 55433, "krishinect_test_disposable", "krishinect_test", True, False
    ):
        return False
    now = datetime.now(IST)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow = today + timedelta(days=1)
    if (not status.enabled or status.can_attempt or status.status != "failed"
            or status.failure_message not in DISPOSABLE_INTERNAL_FAILURES or status.next_attempt_at != tomorrow):
        return False
    identity = (await db.execute(text("""SELECT current_database(), current_user, host(inet_server_addr()),
        inet_server_port(), current_setting('server_version'), postgis_lib_version()"""))).one()
    if tuple(identity) != ("krishinect_test_disposable", "krishinect_test", "127.0.0.1", 55433, "18.4", "3.6.2"):
        return False
    starts = (await db.execute(select(AdminAuditEvent).where(AdminAuditEvent.target_type == INDIA_TARGET,
        AdminAuditEvent.action == STARTED, AdminAuditEvent.created_at >= today).order_by(AdminAuditEvent.created_at.desc()).limit(1))).scalars().all()
    if len(starts) != 1 or starts[0].reason not in {OWNER_ACCEPTANCE_REASON,
            OWNER_ACCEPTANCE_REASON + " (one same-day reconciliation correction retry)",
            OWNER_ACCEPTANCE_REASON + " (explicit internal-failure testing retry)"} or starts[0].created_at != status.last_attempt_at:
        return False
    failure = await db.scalar(select(AdminAuditEvent).where(AdminAuditEvent.target_type == INDIA_TARGET,
        AdminAuditEvent.action == FAILED, AdminAuditEvent.target_id == starts[0].target_id).order_by(
        AdminAuditEvent.created_at.desc()).limit(1))
    if failure is None:
        return False
    try:
        details = json.loads(failure.reason)
        return details["message"] == status.failure_message and details["message"] in DISPOSABLE_INTERNAL_FAILURES and details["retry_at"] is None
    except (ValueError, TypeError, KeyError):
        return False


async def prior_reporting_geography(db):
    """Latest accepted operational observations supply labels only, never prices."""
    return (await db.execute(text("""SELECT DISTINCT state,district FROM mandi_prices
        WHERE source=:source AND district IS NOT NULL AND district<>''
        AND price_date=(SELECT max(price_date) FROM mandi_prices WHERE source=:source)
        ORDER BY state,district"""), {"source": SOURCE})).all()


async def synchronize(settings, *, actor_id=None, reason="Scheduled daily synchronization", session_factory=None, fetch=None, disposable_retry=False):
    if not _enabled(settings):
        raise SyncUnavailable("Automatic synchronization is disabled or provider is not qualified/configured")
    provider = _provider(settings)
    target = INDIA_TARGET if provider == "india_api" else TARGET
    factory = session_factory or get_session_maker()
    attempt = uuid.uuid4()
    async with factory() as db:
        # Same lock used by CSV imports; transaction remains open until atomic
        # import + success audit or rollback. Never use a pooled session lock.
        locked = await db.scalar(select(func.pg_try_advisory_xact_lock(func.hashtext("mandi-import:" + SOURCE))))
        if not locked:
            raise SyncUnavailable("Another market import or synchronization is running")
        status = await sync_status(db, settings)
        if disposable_retry:
            if not await disposable_reconciliation_retry_allowed(db, settings, status):
                raise SyncUnavailable("Disposable reconciliation retry is not permitted")
            reason = OWNER_ACCEPTANCE_REASON + " (explicit internal-failure testing retry)"
        elif status.next_attempt_at and status.next_attempt_at > datetime.now(timezone.utc):
            raise SyncUnavailable("Daily attempt budget or provider cooldown is active")
        async with factory() as audit:
            audit.add(_event(attempt, STARTED, actor_id, reason, target))
            await audit.commit()
        try:
            licence, reference, provenance = LICENCE, REFERENCE, None
            if provider == "india_api":
                evidence = {}
                geography_hints = await prior_reporting_geography(db)
                content, count, stamp, metadata = await india_snapshot(
                    settings, **({"fetch": fetch} if fetch else {}), diagnostics=evidence, geography_hints=geography_hints)
                reference, licence, attribution, version, retrieved = metadata
                reference = f"{reference} | via {INDIA_BASE}/v1/mandi"
                provenance = {"via": INDIA_BASE + "/v1/mandi", "version": version,
                              "retrieved": retrieved, "attribution": attribution,
                              "requests": evidence["requests"], "rows": count}
                if len(json.dumps(provenance, ensure_ascii=False)) + 60 > 500:
                    raise SyncFailure("Intermediary provenance exceeds audit field capacity")
            else:
                content, count, stamp = await fetch_snapshot(settings, fetch=fetch)
            run = await import_prices(db, content, source=SOURCE, licence=licence, reference=reference,
                                      actor_id=actor_id, reason=reason, expand_commodities=True, strict=True, commit=False)
            if run.rejected_count or run.inserted_count + run.updated_count + run.unchanged_count != count:
                raise SyncFailure("Import count did not match the complete snapshot")
            success_reason = (json.dumps({"import": str(run.id), **provenance}, ensure_ascii=False) if provenance
                              else f"Import {run.id}; rows={count}; provider updated={stamp.isoformat()}")
            db.add(_event(attempt, SUCCEEDED, actor_id, success_reason, target))
            await db.commit()
        except (Exception, asyncio.CancelledError) as exc:
            await db.rollback()
            message = str(exc)[:220] if isinstance(exc, (SyncFailure, IndiaFailure)) else "Synchronization interrupted or import failed; existing data retained"
            delay = exc.retry_after if isinstance(exc, (SyncFailure, IndiaFailure)) else 0
            retry_at = datetime.now(timezone.utc) + timedelta(seconds=min(delay, 31536000000)) if delay else None
            async with factory() as audit:
                audit.add(_event(attempt, FAILED, actor_id, json.dumps({"message": message, "retry_at": retry_at.isoformat() if retry_at else None}), target))
                await audit.commit()
            if isinstance(exc, asyncio.CancelledError):
                raise
            raise SyncFailure(message, delay) from None
        return await sync_status(db, settings)


async def _scheduled():
    try:
        settings = get_settings()
        if settings.APP_ENV == "test" and (settings.DATABASE_URL != os.environ.get("TEST_DATABASE_URL")
                or not is_safe_test_database_configuration(
                    test_database_url=os.environ.get("TEST_DATABASE_URL"), app_environment=settings.APP_ENV,
                    mutation_opt_in=os.environ.get("KRISHINECT_ALLOW_TEST_DB_MUTATION"),
                    disposable_acknowledgement=os.environ.get("KRISHINECT_TEST_DB_DISPOSABLE"))):
            raise SyncUnavailable("Disposable database safety gate is closed")
        result = await synchronize(settings)
        print(result.model_dump_json())
    finally:
        await dispose_engine()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scheduled", required=True, action="store_true", help="Explicit invocation by the single external scheduler")
    parser.parse_args()
    try:
        asyncio.run(_scheduled())
    except SyncUnavailable as exc:
        print(f"Synchronization skipped: {exc}")
    except SyncFailure as exc:
        parser.exit(1, f"Synchronization failed: {exc}\n")
    except Exception:
        parser.exit(1, "Synchronization failed: database or configuration error\n")


if __name__ == "__main__":
    main()
