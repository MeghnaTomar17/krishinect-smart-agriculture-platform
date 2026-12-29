"""Owner-only India API disposable acceptance; one live snapshot, no OGD calls."""
import argparse
import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo
import getpass
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

import psycopg2
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT / "backend")
sys.path.insert(0, str(ROOT / "backend"))

from app.core.database_safety import is_safe_test_database_configuration


def preflight(status_only=False):
    if not status_only and input("Type INDIA-API-DISPOSABLE to approve one live snapshot: ") != "INDIA-API-DISPOSABLE":
        raise SystemExit("STOP: no approval")
    password = getpass.getpass("Disposable krishinect_test password (not echoed): ")
    if not password:
        raise SystemExit("STOP: missing password")
    raw = URL.create("postgresql+asyncpg", username="krishinect_test", password=password,
                     host="127.0.0.1", port=55433, database="krishinect_test_disposable").render_as_string(hide_password=False)
    del password
    parsed = make_url(raw)
    if (parsed.drivername, parsed.host, parsed.port, parsed.database, parsed.username, bool(parsed.password), bool(parsed.query)) != (
        "postgresql+asyncpg", "127.0.0.1", 55433, "krishinect_test_disposable", "krishinect_test", True, False
    ):
        raise SystemExit("STOP: parsed target mismatch")
    os.environ.update(TEST_DATABASE_URL=raw, DATABASE_URL=raw, APP_ENV="test",
                      KRISHINECT_ALLOW_TEST_DB_MUTATION="0" if status_only else "1", KRISHINECT_TEST_DB_DISPOSABLE="YES",
                      MANDI_SYNC_ENABLED="true", MANDI_SYNC_PROVIDER="india_api",
                      MANDI_INDIA_API_QUALIFIED="true", MANDI_INDIA_API_MAX_REQUESTS="400", MANDI_INDIA_API_TIMEOUT_SECONDS="1800",
                      MANDI_INDIA_API_DELAY_SECONDS="1", MANDI_SYNC_MAX_ROWS="20000",
                      EMAIL_PROVIDER="memory", GOOGLE_OAUTH_ENABLED="false")
    if not status_only and not is_safe_test_database_configuration(test_database_url=raw, app_environment="test",
                                                mutation_opt_in="1", disposable_acknowledgement="YES"):
        raise SystemExit("STOP: repository mutation gate closed")
    connection = psycopg2.connect(host=parsed.host, port=parsed.port, dbname=parsed.database,
                                  user=parsed.username, password=parsed.password, connect_timeout=5,
                                  options="-c default_transaction_read_only=on")
    try:
        with connection.cursor() as cur:
            cur.execute("""SELECT current_database(), current_user, host(inet_server_addr()), inet_server_port(),
                current_setting('server_version'), postgis_lib_version(), current_setting('transaction_read_only')""")
            if cur.fetchone() != ("krishinect_test_disposable", "krishinect_test", "127.0.0.1", 55433, "18.4", "3.6.2", "on"):
                raise SystemExit("STOP: actual database identity mismatch")
            cur.execute("SELECT version_num FROM alembic_version")
            if cur.fetchall() != [("014_google_oidc",)]:
                raise SystemExit("STOP: unexpected disposable migration revision")
            cur.execute("SELECT count(*) FROM mandi_prices WHERE source='agmarknet-ogd' AND price_date='2026-12-28'")
            if cur.fetchone()[0] != 16200:
                raise SystemExit("STOP: original 16,200 observation baseline does not match")
        print("Disposable identity, revision and baseline verified")
    finally:
        connection.close()


async def run(status_only=False, retry_reconciliation=False):
    from app.core.config import get_settings
    from app.database.session import get_session_maker, dispose_engine
    from app.services import mandi_daily_sync as daily
    from app.services.mandi_import import import_prices

    settings = get_settings()
    if settings.DATABASE_URL != os.environ["TEST_DATABASE_URL"] or settings.APP_ENV != "test":
        raise SystemExit("STOP: effective database settings mismatch")
    factory = get_session_maker()
    captured, evidence = {}, {}
    original = daily.india_snapshot

    async def capture(*args, **kwargs):
        diagnostics = kwargs.setdefault("diagnostics", {})
        try:
            result = await original(*args, **kwargs)
            captured["snapshot"] = result
            return result
        finally:
            evidence.update(diagnostics)

    async def readback(db):
        counts = (await db.execute(text("""SELECT price_date::text, count(*) FROM mandi_prices
            WHERE source='agmarknet-ogd' GROUP BY price_date ORDER BY price_date"""))).all()
        duplicates = await db.scalar(text("""SELECT count(*) FROM (
            SELECT market_id,crop_id,variety,unit,price_date FROM mandi_prices WHERE source='agmarknet-ogd'
            GROUP BY market_id,crop_id,variety,unit,price_date HAVING count(*)>1) d"""))
        return dict(counts), duplicates

    try:
        async with factory() as db:
            await db.execute(text("SET TRANSACTION READ ONLY"))
            before, duplicate_before = await readback(db)
            before_ids = set((await db.execute(text("SELECT id FROM mandi_prices WHERE source='agmarknet-ogd'"))).scalars())
            old = await daily.sync_status(db, settings, provider="ogd")
            selected = await daily.sync_status(db, settings)
            ist = ZoneInfo("Asia/Kolkata")
            def displayed(status):
                result = status.model_dump(mode="json")
                result["next_attempt_ist"] = status.next_attempt_at.astimezone(ist).isoformat() if status.next_attempt_at else None
                return result
            print(json.dumps({"mode": "read_only" if status_only else "live_preflight", "now_ist": datetime.now(ist).isoformat(),
                              "official_observations_by_date": before, "duplicate_identity_groups": duplicate_before,
                              "india_api": displayed(selected), "official_api": displayed(old),
                              "eligible_for_live_acceptance": not duplicate_before and selected.can_attempt}))
            if status_only:
                print("INDIA API STATUS COMPLETE (no provider requests or database writes)")
                return
            if duplicate_before:
                raise SystemExit("STOP: duplicate baseline identity groups detected; preserve records")
            if retry_reconciliation:
                if not await daily.disposable_reconciliation_retry_allowed(db, settings, selected):
                    raise SystemExit("STOP: disposable internal-failure correction retry not permitted")
                print("Explicit disposable internal-failure testing retry permitted; provider gates unchanged")
            elif not selected.can_attempt:
                raise SystemExit("STOP: selected provider attempt/cooldown gate is closed")
        # Wrap the actual validator only to retain the exact payload for replay.
        # All live requests, validation, locks, audit and commit remain in synchronize.
        try:
            with patch.object(daily, "india_snapshot", capture):
                result = await daily.synchronize(settings, reason=daily.OWNER_ACCEPTANCE_REASON,
                                                 disposable_retry=retry_reconciliation)
        except (daily.SyncFailure, daily.SyncUnavailable) as exc:
            print(json.dumps({"status": "failed", "reason": str(exc), **evidence}))
            raise SystemExit("STOP: preserve audit/cooldown; do not repeat") from None
        print(json.dumps({"status": "live_snapshot", **evidence}))
        if result.status != "succeeded":
            raise SystemExit("STOP: sync completion not confirmed")
        content, count, _, metadata = captured["snapshot"]
        async with factory() as db:
            after, duplicates = await readback(db)
            after_ids = set((await db.execute(text("SELECT id FROM mandi_prices WHERE source='agmarknet-ogd'"))).scalars())
            audit = (await db.execute(text("""SELECT reason FROM admin_audit_events
                WHERE target_type='mandi_sync_india_api' AND action='mandi_sync_succeeded'
                ORDER BY created_at DESC LIMIT 1"""))).scalar_one()
            import_id = json.loads(audit)["import"]
            imported = (await db.execute(text("""SELECT inserted_count, updated_count, unchanged_count, rejected_count
                FROM mandi_import_runs WHERE id=CAST(:run AS uuid)"""), {"run": import_id})).one()
            if imported[3] or sum(imported[:3]) != count or len(after_ids - before_ids) != imported[0]:
                raise SystemExit("STOP: live import counts did not reconcile")
            print(json.dumps(dict(zip(("inserted", "updated", "unchanged", "rejected"), imported))))
            official_after = await daily.sync_status(db, settings, provider="ogd")
            if (duplicates or not before_ids.issubset(after_ids) or any(after.get(day, 0) < n for day, n in before.items())
                    or old.last_attempt_at != official_after.last_attempt_at
                    or old.next_attempt_at != official_after.next_attempt_at):
                raise SystemExit("STOP: preservation or official cooldown verification failed")
            print(json.dumps({"before": before, "after": after, "duplicates": duplicates,
                              "official_cooldown_unchanged": True, "sync": result.model_dump(mode="json")}))
            # Reapply exactly the verified payload through the same importer. This
            # checks idempotency without another provider call or cooldown override.
            replay = await import_prices(db, content, source=daily.SOURCE, licence=metadata[1],
                                         reference=f"{metadata[0]} | via {daily.INDIA_BASE}/v1/mandi", expand_commodities=True, strict=True, commit=False)
            counts = (replay.inserted_count, replay.updated_count, replay.unchanged_count, replay.rejected_count)
            replay_after, replay_duplicates = await readback(db)
            await db.rollback()
            if counts != (0, 0, count, 0) or replay_after != after or replay_duplicates:
                raise SystemExit("STOP: exact-payload replay did not reconcile")
            print(json.dumps({"replay_inserted": counts[0], "replay_updated": counts[1],
                              "replay_unchanged": counts[2], "replay_rejected": counts[3],
                              "replay_rolled_back": True}))
        print("INDIA API DISPOSABLE ACCEPTANCE PASSED")
    finally:
        await dispose_engine()


if __name__ == "__main__":
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        modes = parser.add_mutually_exclusive_group()
        modes.add_argument("--status", action="store_true", help="Read-only disposable status; no network requests or writes")
        modes.add_argument("--retry-reconciliation", "--retry-testing", action="store_true",
                           help="Explicit disposable correction retry after an internal reconciliation/time/request budget failure")
        args = parser.parse_args()
        preflight(status_only=args.status)
        asyncio.run(run(status_only=args.status, retry_reconciliation=args.retry_reconciliation))
    except SystemExit:
        raise
    except Exception as exc:
        # Driver exceptions may include connection strings; never print their text.
        raise SystemExit("STOP: acceptance failed (" + type(exc).__name__ + "); inspect existing audit, do not repeat") from None
