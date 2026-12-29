"""Export only the accepted India API observations, then read-only plan dev import.

No provider requests, writes to either database, or credentials in files. The
canonical CSV is reconstructed from committed rows, not the original HTTP body.
"""
import argparse
import csv
import getpass
import hashlib
import io
import json
from contextlib import closing
from datetime import date
from pathlib import Path

import psycopg2

from local_release_db import configured_url, connect_readonly, identity, snapshot, require_reconciled, emit
from app.services.agmarknet_sync import OUTPUT, SOURCE, market_identity
from app.services.mandi_import import parse_row

DAY = date(2026, 12, 29)
COUNT = 14141
VERSION = "df089681fe6f"
RETRIEVED = "2026-12-29T15:22:47Z"
ROOT = Path(r"D:\workspace\krishinect-local-release-private\india-api-20261229-transfer-v1")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def parse_payload(content):
    records = list(csv.DictReader(io.StringIO(content.decode("utf-8"))))
    if len(records) != COUNT:
        raise RuntimeError("Expected exactly 14,141 observations")
    parsed = []
    keys = set()
    for raw in records:
        row = parse_row(raw)
        market_key = sha(json.dumps(market_identity({"state": row["state"], "district": row["district"],
                         "market": row["market_name"]}), ensure_ascii=False).encode())
        key = tuple(row[k] for k in ("market_key", "commodity", "variety", "unit", "price_date"))
        if (row["price_date"] != DAY or row["unit"] != "quintal" or row["market_key"] != market_key
                or key in keys or not row["district"] or row["location"] is not None):
            raise RuntimeError("Invalid transfer identity, date, unit or coordinates")
        keys.add(key)
        parsed.append(row)
    return parsed


def export():
    if ROOT.exists():
        raise RuntimeError("Transfer directory already exists; preserve it and review")
    password = getpass.getpass("Disposable krishinect_test password (not echoed): ")
    if not password:
        raise RuntimeError("Dedicated disposable password required")
    with closing(psycopg2.connect(host="127.0.0.1", port=55433, dbname="krishinect_test_disposable",
                 user="krishinect_test", password=password, connect_timeout=5,
                 options="-c default_transaction_read_only=on -c statement_timeout=30000")) as conn, conn.cursor() as q:
        del password
        conn.set_session(readonly=True, isolation_level="REPEATABLE READ")
        q.execute("""SELECT current_database(),current_user,host(inet_server_addr()),inet_server_port(),
                  current_setting('transaction_read_only'),current_setting('server_version'),postgis_lib_version()""")
        if q.fetchone() != ("krishinect_test_disposable", "krishinect_test", "127.0.0.1", 55433, "on", "18.4", "3.6.2"):
            raise RuntimeError("Unexpected disposable identity")
        q.execute("SELECT version_num FROM alembic_version")
        if q.fetchall() != [("014_google_oidc",)]:
            raise RuntimeError("Unexpected disposable revision")
        q.execute("""SELECT target_id::text,created_at,reason FROM admin_audit_events
                     WHERE target_type='mandi_sync_india_api' AND action='mandi_sync_succeeded'""")
        matches = []
        for attempt, timestamp, reason in q.fetchall():
            details = json.loads(reason)
            if (details.get("version"), details.get("retrieved"), details.get("rows")) == (VERSION, RETRIEVED, COUNT):
                matches.append((attempt, timestamp, details))
        if len(matches) != 1:
            raise RuntimeError("Expected exactly one matching accepted synchronization audit")
        attempt, timestamp, details = matches[0]
        q.execute("""SELECT source,licence,reference,checksum_sha256,inserted_count,updated_count,
                     unchanged_count,rejected_count,latest_observation,finished_at FROM mandi_import_runs WHERE id=%s""",
                  (details["import"],))
        run = q.fetchone()
        if (not run or run[0] != SOURCE or tuple(run[4:9]) != (COUNT, 0, 0, 0, DAY)
                or not run[9] or not run[2] or "api.dharun.dev/v1/mandi" not in run[2]):
            raise RuntimeError("Accepted import metadata did not reconcile")
        q.execute("SELECT price_date::text,count(*) FROM mandi_prices WHERE source=%s GROUP BY price_date", (SOURCE,))
        coverage = dict(q.fetchall())
        if coverage.get("2026-12-28") != 16200 or coverage.get(str(DAY)) != COUNT:
            raise RuntimeError("Accepted historical coverage no longer reconciles")
        q.execute("""SELECT m.source_market_key,m.name,m.state,m.district,c.name,p.variety,p.price_date,
                     p.unit,p.price_min,p.price_modal,p.price_max FROM mandi_prices p
                     JOIN mandi_markets m ON m.id=p.market_id AND m.source=p.source
                     JOIN crop_categories c ON c.id=p.crop_id
                     WHERE p.source=%s AND p.import_run_id=%s ORDER BY m.source_market_key,c.name,p.variety,p.unit,p.price_date""",
                  (SOURCE, details["import"]))
        stream = io.StringIO(newline="")
        writer = csv.writer(stream)
        writer.writerow(OUTPUT)
        writer.writerows(q.fetchall())
        content = stream.getvalue().encode("utf-8")
        parse_payload(content)
        metadata = {"source": SOURCE, "licence": run[1], "reference": run[2], "source_version": VERSION,
                    "source_retrieved": RETRIEVED, "source_attribution": details.get("attribution"),
                    "disposable_import_id": details["import"], "disposable_attempt_id": attempt,
                    "disposable_success_at": timestamp.isoformat(), "original_import_sha256": run[3],
                    "reconstructed_csv_sha256": sha(content), "rows": COUNT, "coverage": coverage,
                    "observation_date": str(DAY), "original_payload_bytes_recovered": False}
        conn.rollback()
    ROOT.mkdir(exist_ok=False)
    (ROOT / "observations.csv").write_bytes(content)
    (ROOT / "manifest.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    emit({"directory": str(ROOT), **metadata, "manifest_sha256": sha((ROOT / "manifest.json").read_bytes())})


def plan():
    metadata = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    content = (ROOT / "observations.csv").read_bytes()
    if (metadata["reconstructed_csv_sha256"] != sha(content) or metadata["source"] != SOURCE
            or metadata["source_version"] != VERSION or metadata["source_retrieved"] != RETRIEVED
            or metadata["rows"] != COUNT):
        raise RuntimeError("Transfer manifest/payload mismatch")
    rows = parse_payload(content)
    u, _ = configured_url()
    baseline = snapshot(u)
    require_reconciled(baseline)
    if baseline["revision"] != "014_google_oidc" or baseline["knowledge"]["missing_keys"]:
        raise RuntimeError("Development revision or catalogue mismatch")
    with closing(connect_readonly(u)) as conn, conn.cursor() as q:
        conn.set_session(readonly=True, isolation_level="REPEATABLE READ")
        identity(q)
        q.execute("SELECT id,name,slug FROM crop_categories")
        categories = {}
        for cid, name, slug in q.fetchall():
            for label in (name, slug):
                key = label.casefold()
                if key in categories and categories[key] != cid:
                    raise RuntimeError("Ambiguous development commodity identity")
                categories[key] = cid
        q.execute("""SELECT m.source_market_key,p.crop_id,p.variety,p.unit,p.price_date,p.price_min,p.price_modal,p.price_max
                     FROM mandi_prices p JOIN mandi_markets m ON m.id=p.market_id AND m.source=p.source
                     WHERE p.source=%s AND p.price_date=%s""", (SOURCE, DAY))
        existing = {}
        for *key, low, modal, high in q.fetchall():
            if tuple(key) in existing:
                raise RuntimeError("Duplicate development observations")
            existing[tuple(key)] = (low, modal, high)
        keys, new_categories = set(), set()
        inserts = unchanged = conflicts = 0
        for row in rows:
            cid = categories.get(row["commodity"])
            if cid is None:
                new_categories.add(row["commodity"])
                cid = row["commodity"]
            key = (row["market_key"], cid, row["variety"], row["unit"], row["price_date"])
            if key in keys:
                raise RuntimeError("Duplicate resolved target identity")
            keys.add(key)
            values = tuple(row[k] for k in ("price_min", "price_modal", "price_max"))
            if key not in existing:
                inserts += 1
            elif existing[key] == values:
                unchanged += 1
            else:
                conflicts += 1
        if conflicts or set(existing) - keys:
            raise RuntimeError("Target has conflicting or additional same-day observations; manual review required")
        conn.rollback()
    emit({"identity": baseline["identity"], "revision": baseline["revision"], "expected_inserted": inserts,
          "expected_unchanged": unchanged, "expected_updated": 0, "new_commodity_names": sorted(new_categories),
          "official_baseline": baseline["mandi"]["sources"], "csv_sha256": sha(content),
          "manifest_sha256": sha((ROOT / "manifest.json").read_bytes()), "database_writes": False})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("export", "plan"))
    args = parser.parse_args()
    try:
        (export if args.action == "export" else plan)()
    except Exception as exc:
        # Driver/credential errors are never logged verbatim.
        raise SystemExit("STOP: " + (str(exc) if type(exc) is RuntimeError else type(exc).__name__)) from None
