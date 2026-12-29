"""Owner-operated, strictly read-only Batch A local database inventory.

Never imports, migrates, seeds, updates, or deletes. Does not read .env or print
credentials. Use only on the owner's explicitly selected loopback instance.
"""

import argparse
import getpass
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import psycopg2
from psycopg2.extras import RealDictCursor


ROOT = Path(__file__).resolve().parents[1]
PILOTS = (
    ("Haryana", "Jhajar", "Beri APMC", 28.69052, 76.57487),
    ("Haryana", "Sonipat", "Gohana APMC", 29.14740, 76.68469),
    ("Maharashtra", "Mumbai", "Mumbai-Onion & Potato Market", 19.07262, 73.00630),
)


def emit(label, result):
    print(f"{label}={json.dumps(result, default=str, ensure_ascii=True)}")


def read_mandi_sync(cur):
    """Narrow, coherent readback; no provider call or synchronization lock."""
    ist = ZoneInfo("Asia/Kolkata")
    cur.execute("""SELECT action, target_id, created_at,
        CASE WHEN action='mandi_sync_failed' THEN reason ELSE NULL END AS failure_details
        FROM admin_audit_events WHERE target_type='mandi_sync'
        ORDER BY created_at DESC,id DESC LIMIT 12""")
    events = [dict(row) for row in cur.fetchall()]
    for event in events:
        raw = event.pop("failure_details")
        event["created_at"] = event["created_at"].astimezone(ist).isoformat()
        if raw:
            try:
                details = json.loads(raw)
                # These are the service's already-sanitized failure messages,
                # not request URLs, credentials or arbitrary admin reasons.
                event["failure_message"] = details["message"]
                event["retry_at"] = details.get("retry_at")
            except (ValueError, TypeError, KeyError):
                event["failure_message"] = "Unrecognized failure record; raw reason omitted"
    emit("recent_sync_events", events)
    cur.execute("""SELECT target_id,created_at FROM admin_audit_events
        WHERE target_type='mandi_sync' AND action='mandi_sync_started'
        ORDER BY created_at DESC,id DESC LIMIT 1""")
    start = cur.fetchone()
    cur.execute("""SELECT max(created_at) AS last_success_at FROM admin_audit_events
        WHERE target_type='mandi_sync' AND action='mandi_sync_succeeded'""")
    last_success = cur.fetchone()["last_success_at"]
    now = datetime.now(timezone.utc)
    state, next_at, failure = "not_run", None, None
    if start:
        next_at = (start["created_at"].astimezone(ist) + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        cur.execute("""SELECT action,reason FROM admin_audit_events
            WHERE target_type='mandi_sync' AND target_id=%s
            AND action IN ('mandi_sync_failed','mandi_sync_succeeded')
            ORDER BY created_at DESC,id DESC LIMIT 1""", (start["target_id"],))
        result = cur.fetchone()
        if result and result["action"] == "mandi_sync_failed":
            state = "failed"
            try:
                details = json.loads(result["reason"])
                failure = details["message"]
                if details.get("retry_at"):
                    next_at = max(next_at, datetime.fromisoformat(details["retry_at"]))
            except (ValueError, TypeError, KeyError):
                failure = "Unrecognized failure record; retry eligibility cannot be established"
                next_at = None
        elif result:
            state = "succeeded"
        else:
            state = "interrupted" if now - start["created_at"] > timedelta(minutes=20) else "running"
    emit("sync_status_readback", {"state": state, "latest_attempt": start["target_id"] if start else None,
         "last_attempt_ist": start["created_at"].astimezone(ist).isoformat() if start else None,
         "last_success_ist": last_success.astimezone(ist).isoformat() if last_success else None,
         "failure_message": failure, "now_ist": now.astimezone(ist).isoformat(),
         "earliest_retry_ist": next_at.astimezone(ist).isoformat() if next_at else None,
         "time_gate_open": (next_at <= now) if next_at else (True if not start else None)})
    cur.execute("""SELECT id,created_at,finished_at,inserted_count,updated_count,unchanged_count,rejected_count,latest_observation
        FROM mandi_import_runs WHERE source='agmarknet-ogd' ORDER BY created_at DESC,id DESC LIMIT 5""")
    emit("recent_official_import_runs", [dict(row) for row in cur.fetchall()])
    if start:
        cur.execute("""SELECT count(*) AS import_runs,coalesce(sum(inserted_count),0) AS inserted,
            coalesce(sum(updated_count),0) AS updated FROM mandi_import_runs
            WHERE source='agmarknet-ogd' AND created_at >= %s""", (start["created_at"],))
        emit("all_official_imports_since_latest_start_including_manual", dict(cur.fetchone()))
    cur.execute("""SELECT count(*) AS official_observations,min(price_date) AS earliest,max(price_date) AS latest
        FROM mandi_prices WHERE source='agmarknet-ogd'""")
    emit("official_coverage", dict(cur.fetchone()))
    print("MANDI SYNC READBACK COMPLETE (no writes or provider requests)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, choices=("disposable", "development"))
    parser.add_argument("--role", help="Explicit local development login role; not a password")
    parser.add_argument("--mandi-sync-only", action="store_true", help="Inspect only disposable Mandi sync audit and import counts")
    args = parser.parse_args()
    if args.mandi_sync_only and args.target != "disposable":
        parser.error("Mandi sync readback requires disposable target")
    if args.target == "disposable":
        port, database, role = 55433, "krishinect_test_disposable", "krishinect_test"
        if args.role and args.role != role:
            parser.error("Disposable role must be krishinect_test")
    else:
        port, database, role = 5432, "krishinect", args.role
        if not role:
            parser.error("Specify the existing local development login role explicitly")
    print(f"Read-only target: 127.0.0.1:{port}/{database} as {role}")
    if input("Type READ-ONLY to confirm the intended local target: ") != "READ-ONLY":
        raise SystemExit("Cancelled; no connection attempted")
    password = getpass.getpass("Database password (not echoed): ")
    if not password:
        raise SystemExit("No password; no connection attempted")
    try:
        conn = psycopg2.connect(host="127.0.0.1", port=port, dbname=database, user=role,
                                password=password, connect_timeout=5,
                                options="-c default_transaction_read_only=on -c statement_timeout=15000")
    except psycopg2.Error:
        raise SystemExit("Connection refused or authentication failed; no credentials printed") from None
    finally:
        del password
    try:
        conn.set_session(readonly=True, isolation_level="REPEATABLE READ")
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""SELECT current_database() AS db, current_user AS role, host(inet_server_addr()) AS host,
                inet_server_port() AS port, current_setting('transaction_read_only') AS read_only,
                current_setting('server_version') AS postgres, postgis_lib_version() AS postgis""")
            identity = dict(cur.fetchone())
            if (identity['db'], identity['role'], identity['host'], identity['port'], identity['read_only']) != (
                database, role, '127.0.0.1', port, 'on'
            ):
                raise SystemExit("STOP: server identity/read-only mismatch")
            if args.target == 'disposable' and (identity['postgres'], identity['postgis']) != ('18.4', '3.6.2'):
                raise SystemExit("STOP: unexpected disposable PostgreSQL/PostGIS version")
            emit('identity', identity)
            cur.execute('SELECT version_num FROM alembic_version')
            revisions = [row['version_num'] for row in cur.fetchall()]
            emit('migration', revisions)
            if revisions not in (['012_mandi_commodity_scope'], ['013_knowledge_catalogue'], ['014_google_oidc']):
                raise SystemExit('STOP: unexpected migration; no further queries')
            if args.mandi_sync_only:
                if revisions != ['014_google_oidc']:
                    raise SystemExit('STOP: unexpected disposable migration')
                read_mandi_sync(cur)
                return
            cur.execute("""SELECT count(*) AS official_observations, count(DISTINCT crop_id) AS observed_commodities,
                count(DISTINCT market_id) AS observed_market_ids, count(DISTINCT state) AS observed_states_uts,
                min(price_date) AS earliest, max(price_date) AS latest,
                count(*) FILTER (WHERE unit IS DISTINCT FROM 'quintal') AS non_quintal
                FROM mandi_prices WHERE source='agmarknet-ogd'""")
            emit('official_coverage', dict(cur.fetchone()))
            cur.execute("""SELECT (SELECT count(*) FROM crop_categories) AS total_categories,
                (SELECT count(*) FROM crop_categories WHERE mandi_only) AS mandi_only_categories,
                (SELECT count(*) FROM mandi_markets WHERE source='agmarknet-ogd') AS official_markets,
                (SELECT count(*) FROM mandi_markets WHERE source='agmarknet-ogd' AND location IS NOT NULL
                  AND location_source IS NOT NULL) AS sourced_located_markets""")
            emit('taxonomy_and_markets', dict(cur.fetchone()))
            cur.execute("""SELECT count(*) AS duplicate_groups FROM (SELECT market_id,crop_id,variety,unit,price_date
                FROM mandi_prices WHERE source='agmarknet-ogd' GROUP BY market_id,crop_id,variety,unit,price_date
                HAVING count(*)>1) d""")
            emit('duplicates', dict(cur.fetchone()))
            cur.execute("""SELECT id, checksum_sha256, inserted_count, updated_count, unchanged_count, rejected_count,
                latest_observation, finished_at FROM mandi_import_runs WHERE source='agmarknet-ogd'
                ORDER BY created_at DESC LIMIT 5""")
            emit('recent_official_import_runs', [dict(row) for row in cur.fetchall()])
            for state, district, name, lat, lon in PILOTS:
                cur.execute("""SELECT m.source_market_key, round(ST_Y(m.location)::numeric,5) AS latitude,
                    round(ST_X(m.location)::numeric,5) AS longitude, m.location_source, count(p.id) AS observations
                    FROM mandi_markets m LEFT JOIN mandi_prices p ON p.market_id=m.id AND p.source=m.source
                    WHERE m.source='agmarknet-ogd' AND m.state=%s AND m.district=%s AND m.name=%s GROUP BY m.id""",
                            (state, district, name))
                rows = [dict(row) for row in cur.fetchall()]
                matched = len(rows) == 1 and rows[0]['latitude'] is not None and (
                    float(rows[0]['latitude']), float(rows[0]['longitude'])) == (lat, lon) and bool(
                    rows[0]['location_source']) and rows[0]['observations'] > 0
                emit('pilot', {'identity': [state, district, name], 'matched': matched, 'records': rows})
            manifest = json.loads((ROOT / 'backend/knowledge/starter_corpus.json').read_text(encoding='utf-8'))
            expected = {row['source_key']: hashlib.sha256(row['text'].encode()).hexdigest() for row in manifest}
            cur.execute("""SELECT d.source_key, d.content_sha256, count(c.id) AS passages FROM knowledge_documents d
                LEFT JOIN knowledge_chunks c ON c.document_id=d.id WHERE d.source_key=ANY(%s) GROUP BY d.id""",
                        (list(expected),))
            actual = {row['source_key']: row for row in cur.fetchall()}
            cur.execute('SELECT count(*) AS total_documents FROM knowledge_documents')
            total = cur.fetchone()['total_documents']
            emit('knowledge_manifest', {'expected': len(expected), 'present': len(actual),
                 'missing': sorted(set(expected) - set(actual)),
                 'hash_or_passage_mismatch': sorted(k for k, r in actual.items()
                                                    if r['content_sha256'] != expected[k] or not r['passages']),
                 'other_documents_count': total - len(actual)})
            print('READBACK COMPLETE (no writes; inspect actual coverage/mismatches before marking acceptance)')
    except psycopg2.Error:
        raise SystemExit('Read-only database query failed; no writes performed; review schema/connection locally') from None
    finally:
        conn.rollback()
        conn.close()


if __name__ == '__main__':
    main()
