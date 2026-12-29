"""Owner-reviewed development release preparation. No disposable data transfer."""
import argparse
import csv
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import psycopg2
from psycopg2 import sql
from alembic.config import Config
from alembic.script import ScriptDirectory
from dotenv import dotenv_values
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))
from app.services.agmarknet_sync import attach_locations, read_export
from app.services.mandi_import import parse_row
from app.services.knowledge_bundle import load_bundle

HEAD = "014_google_oidc"
CHAIN = ("012_mandi_commodity_scope", "013_knowledge_catalogue", HEAD)
PRICE_FILE = Path(r"D:\workspace\krishinect-operational-mandi\agmarknet_latest.csv")
LOCATION_FILE = PRICE_FILE.with_name("market_locations_pilot.csv")
CORPUS = BACKEND / "knowledge/starter_corpus.json"
NORMALIZED_SHA = "b05d6f60e0e8013f6d9152327c8353c9a1811651cdceb68a97f2706fec8dcf4c"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def emit(data):
    print(json.dumps(data, default=str, indent=2, ensure_ascii=True), flush=True)


def configured_url():
    """Read only the existing local .env; ignore inherited DB/test overrides."""
    values = dotenv_values(BACKEND / ".env", interpolate=False)
    u = make_url(values.get("DATABASE_URL") or "")
    if (u.drivername != "postgresql+asyncpg" or u.host not in ("localhost", "127.0.0.1")
            or u.port != 5432 or u.database != "krishinect" or u.username != "postgres"
            or not u.password or u.query):
        raise RuntimeError("Unexpected development configuration; review target, do not substitute")
    return u.set(host="127.0.0.1"), values


def assert_chain():
    config = Config(str(BACKEND / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND / "alembic"))
    scripts = ScriptDirectory.from_config(config)
    if scripts.get_heads() != [HEAD]:
        raise RuntimeError("Repository head changed; review a new migration plan")
    for parent, child in zip(CHAIN, CHAIN[1:]):
        if scripts.get_revision(child).down_revision != parent:
            raise RuntimeError("Migration chain changed")
    return {r: digest(Path(scripts.get_revision(r).path)) for r in CHAIN}


def connect_readonly(u):
    return psycopg2.connect(host=u.host, port=u.port, dbname=u.database, user=u.username,
                            password=u.password, connect_timeout=5,
                            options="-c default_transaction_read_only=on -c statement_timeout=30000 -c search_path=public")


def identity(cursor):
    cursor.execute("""SELECT current_database(),current_user,host(inet_server_addr()),inet_server_port(),
        current_setting('transaction_read_only'),current_setting('server_version'),
        (SELECT extversion FROM pg_extension WHERE extname='postgis')""")
    result = cursor.fetchone()
    if result != ("krishinect", "postgres", "127.0.0.1", 5432, "on", "18.4", "3.6.2"):
        raise RuntimeError("Unexpected actual development database or version")
    return list(result)


def snapshot(u):
    migrations = assert_chain()
    with closing(connect_readonly(u)) as conn, conn.cursor() as q:
        conn.set_session(readonly=True, isolation_level="REPEATABLE READ")
        actual = identity(q)
        q.execute("SELECT version_num FROM alembic_version")
        revisions = q.fetchall()
        if len(revisions) != 1 or revisions[0][0] not in CHAIN:
            raise RuntimeError("Unexpected actual database revision")
        revision = revisions[0][0]
        q.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")
        counts = {}
        content_fingerprints = {}
        for (table,) in q.fetchall():
            if table in ("spatial_ref_sys", "alembic_version"):
                continue
            q.execute(sql.SQL("SELECT count(*) FROM public.{}").format(sql.Identifier(table)))
            counts[table] = q.fetchone()[0]
            # Aggregate hashes of complete rows, not their private values. Compare
            # the same schema before/after backup to detect same-count changes.
            q.execute(sql.SQL("""SELECT encode(sha256(convert_to(coalesce(string_agg(h,'' ORDER BY h),''),'UTF8')),'hex')
                FROM (SELECT encode(sha256(convert_to(t::text,'UTF8')),'hex') AS h FROM public.{} t) q""").format(sql.Identifier(table)))
            content_fingerprints[table] = q.fetchone()[0]
        q.execute("SELECT role::text,count(*) FROM users GROUP BY role ORDER BY role")
        roles = dict(q.fetchall())
        q.execute("""SELECT count(*),count(*) FILTER (WHERE state IS DISTINCT FROM 'idle')
            FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid() AND backend_type='client backend'""")
        other_connections, active_connections = q.fetchone()
        q.execute("SELECT count(*) FROM users WHERE email LIKE 'pc-%@example.com' OR email LIKE 'qa-%@example.com'")
        fixture_patterns = q.fetchone()[0]
        q.execute("SELECT source,count(*),min(price_date),max(price_date) FROM mandi_prices GROUP BY source ORDER BY source")
        sources = [[source, count, str(first), str(last)] for source, count, first, last in q.fetchall()]
        q.execute("""SELECT checksum_sha256,inserted_count,updated_count,unchanged_count,rejected_count
            FROM mandi_import_runs WHERE source='agmarknet-ogd' ORDER BY created_at""")
        runs = [list(row) for row in q.fetchall()]
        q.execute("SELECT id,name,slug,mandi_only FROM crop_categories")
        categories = {}
        category_count = mandi_only_count = 0
        for cid, name, slug, mandi_only in q.fetchall():
            category_count += 1
            mandi_only_count += int(mandi_only)
            for key in (name.casefold(), slug.casefold()):
                if key in categories and categories[key] != cid:
                    raise RuntimeError("Ambiguous existing commodity identity")
                categories[key] = cid
        normalized = attach_locations(read_export(PRICE_FILE.read_bytes(), "quintal"), LOCATION_FILE.read_bytes())
        normalized_sha = hashlib.sha256(normalized).hexdigest()
        if normalized_sha != NORMALIZED_SHA:
            raise RuntimeError("Approved normalized mandi payload hash changed")
        planned = {}
        expected_locations = {}
        for raw in csv.DictReader(io.StringIO(normalized.decode("utf-8"))):
            row = parse_row(raw)
            cid = categories.get(row["commodity"])
            if cid is None:
                raise RuntimeError("Missing approved commodity; separate reconciliation needed")
            key = (row["market_key"], cid, row["variety"], row["unit"], row["price_date"])
            value = tuple(row[k] for k in ("price_min", "price_modal", "price_max"))
            if key in planned and planned[key] != value:
                raise RuntimeError("Conflicting input price identity")
            planned[key] = value
            if row["location"]:
                expected_locations[row["market_key"]] = row["location"]
        q.execute("""SELECT m.source_market_key,p.crop_id,p.variety,p.unit,p.price_date,p.price_min,p.price_modal,p.price_max
            FROM mandi_prices p JOIN mandi_markets m ON m.id=p.market_id AND m.source=p.source
            WHERE p.source='agmarknet-ogd'""")
        observed = {}
        duplicate = 0
        for *key, low, modal, high in q.fetchall():
            key = tuple(key)
            duplicate += int(key in observed)
            observed[key] = (low, modal, high)
        q.execute("""SELECT source_market_key,ST_Y(location),ST_X(location),location_source
            FROM mandi_markets WHERE source='agmarknet-ogd' AND location IS NOT NULL""")
        located = {key: (lat, lng, source) for key, lat, lng, source in q.fetchall()}
        pilot_match = sum(
            key in located and abs(located[key][0]-lat) < 1e-8 and abs(located[key][1]-lng) < 1e-8
            and located[key][2] == source for key, (lat, lng, source) in expected_locations.items()
        )
        docs = load_bundle(CORPUS)
        expected = {d.source_key: hashlib.sha256(d.text.encode()).hexdigest() for d in docs}
        q.execute("""SELECT d.source_key,d.content_sha256,count(c.id) FROM knowledge_documents d
            LEFT JOIN knowledge_chunks c ON c.document_id=d.id GROUP BY d.id""")
        existing_docs = {key: (sha, count) for key, sha, count in q.fetchall()}
        missing_docs = sorted(expected.keys()-existing_docs.keys())
        conflicts = sorted(key for key in expected.keys() & existing_docs.keys()
                           if existing_docs[key][0] != expected[key] or existing_docs[key][1] == 0)
        if revision != CHAIN[0]:
            q.execute("SELECT source_key,category,verified_on FROM knowledge_documents WHERE source_key=ANY(%s)", (list(expected),))
            expected_meta = {d.source_key: (d.category, d.verified_on) for d in docs}
            conflicts = sorted(set(conflicts) | {key for key, category, verified in q.fetchall()
                                                if (category, verified) != expected_meta[key]})
        report = {
            "identity": actual, "revision": revision, "head": HEAD, "migration_sha256": migrations,
            "table_counts": counts, "content_fingerprints": content_fingerprints,
            "roles": roles, "known_fixture_pattern_count": fixture_patterns,
            "other_dev_connections": other_connections, "active_other_dev_connections": active_connections,
            "mandi": {"sources": sources, "import_runs": runs, "categories": category_count,
                      "mandi_only_categories": mandi_only_count, "normalized_sha256": normalized_sha,
                      "expected_unique": len(planned), "actual_unique": len(observed),
                      "exact": sum(observed.get(k) == v for k,v in planned.items()),
                      "missing": len(planned.keys()-observed.keys()), "extra": len(observed.keys()-planned.keys()),
                      "conflicts": sum(observed[k] != planned[k] for k in planned.keys() & observed.keys()),
                      "duplicate_keys": duplicate, "expected_pilots": len(expected_locations),
                      "matched_pilots": pilot_match},
            "knowledge": {"expected": len(expected), "missing_keys": missing_docs,
                          "conflict_keys": conflicts, "other_documents": len(existing_docs.keys()-expected.keys()),
                          "manifest_sha256": digest(CORPUS)},
        }
        conn.rollback()
        return report


def require_reconciled(report):
    m = report["mandi"]
    if (m["missing"] or m["conflicts"] or m["duplicate_keys"] or m["exact"] != m["expected_unique"]
            or m["matched_pilots"] != m["expected_pilots"] or report["knowledge"]["conflict_keys"]):
        raise RuntimeError("Source mismatch; no automatic overwrite or repeat import")


def stable_snapshot(report):
    return {k:v for k,v in report.items() if k not in ("other_dev_connections", "active_other_dev_connections")}


def dump_tools():
    result = []
    for name in ("pg_dump", "pg_restore"):
        path = shutil.which(name) or str(Path(r"C:\Program Files\PostgreSQL\18\bin") / (name + ".exe"))
        check = subprocess.run([path, "--version"], capture_output=True, text=True, check=True)
        if " 18." not in check.stdout:
            raise RuntimeError("Require PostgreSQL 18 dump/restore tools")
        result.append(path)
    return result


def backup(u, root):
    earlier = snapshot(u)
    require_reconciled(earlier)
    if earlier["active_other_dev_connections"]:
        raise RuntimeError("Active development database client detected; stop it before backup")
    root = root.resolve()
    if root == ROOT or ROOT in root.parents:
        raise RuntimeError("Backup must be outside the repository")
    root.mkdir(parents=True, exist_ok=True)
    folder = root / datetime.now(timezone.utc).strftime("development-%Y%m%dT%H%M%S%fZ")
    folder.mkdir(exist_ok=False)
    path = folder / "krishinect.dump"
    pg_dump, pg_restore = dump_tools()
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith("PG")}
    env.update(PGPASSWORD=u.password, PGOPTIONS="-c default_transaction_read_only=on")
    try:
        subprocess.run([pg_dump, "--no-password", "--host", u.host, "--port", str(u.port),
                        "--username", u.username, "--dbname", u.database, "--format=custom",
                        "--file", str(path)], env=env, capture_output=True, check=True)
    finally:
        env.pop("PGPASSWORD", None)
    toc = subprocess.run([pg_restore, "--list", str(path)], capture_output=True, text=True, check=True).stdout
    if not path.stat().st_size or "TABLE DATA public users" not in toc or "TABLE DATA public alembic_version" not in toc:
        raise RuntimeError("Backup archive list validation failed")
    # Read every archive payload without connecting to any database, discarding SQL.
    subprocess.run([pg_restore, "--file", os.devnull, str(path)], capture_output=True, check=True)
    after = snapshot(u)
    if stable_snapshot(after) != stable_snapshot(earlier) or after["active_other_dev_connections"]:
        raise RuntimeError("Database changed during backup; keep archive, but do not approve it")
    manifest = {"backup_sha256": digest(path), "backup_bytes": path.stat().st_size,
                "archive_list_checked": True, "archive_payload_read_checked": True, "snapshot": after}
    (folder / "BACKUP_MANIFEST.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    emit({"backup_dir": str(folder), "backup_sha256": manifest["backup_sha256"], "backup_bytes": manifest["backup_bytes"],
          "manifest_sha256": digest(folder / "BACKUP_MANIFEST.json"), "revision": after["revision"],
          "archive_verified": True, "database_changes": False})


def safe_backend_env(u, values):
    allowed = {"SYSTEMROOT", "WINDIR", "COMSPEC", "PATH", "PATHEXT", "TEMP", "TMP", "HOME",
               "USERPROFILE", "LOCALAPPDATA", "APPDATA", "PROGRAMDATA", "PROGRAMFILES",
               "PROGRAMFILES(X86)", "SYSTEMDRIVE", "COMMONPROGRAMFILES"}
    env = {name: value for name, value in os.environ.items() if name.upper() in allowed}
    env.update(DATABASE_URL=u.render_as_string(hide_password=False), APP_ENV="development",
               JWT_SECRET_KEY=values["JWT_SECRET_KEY"], GOOGLE_OAUTH_ENABLED="false",
               EMAIL_PROVIDER="disabled", WEATHER_PROVIDER="disabled")
    return env


def apply(u, values, folder, approved_manifest):
    folder = folder.resolve()
    manifest_path = folder / "BACKUP_MANIFEST.json"
    if digest(manifest_path) != approved_manifest.lower():
        raise RuntimeError("Backup manifest differs from reviewed SHA-256")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (not manifest["archive_payload_read_checked"] or digest(folder / "krishinect.dump") != manifest["backup_sha256"]
            or (folder / "krishinect.dump").stat().st_size != manifest["backup_bytes"]):
        raise RuntimeError("Backup verification failed")
    current = snapshot(u)
    require_reconciled(current)
    if current["other_dev_connections"]:
        raise RuntimeError("Disconnect other development clients (including pgAdmin) before migration")
    if stable_snapshot(current) != stable_snapshot(manifest["snapshot"]):
        raise RuntimeError("Database or input changed since backup; inspect and back up again")
    emit(current)
    if input("Type APPLY-KRISHINECT-DEVELOPMENT-014 to approve migration and missing catalogue ONLY: ") != "APPLY-KRISHINECT-DEVELOPMENT-014":
        raise RuntimeError("Owner approval withheld; no writes")
    if snapshot(u) != current:
        raise RuntimeError("Database changed after approval; stop")
    env = safe_backend_env(u, values)
    if current["revision"] != HEAD:
        subprocess.run([sys.executable, "-B", "-m", "alembic", "upgrade", HEAD], cwd=BACKEND, env=env,
                       capture_output=True, check=True)
    migrated = snapshot(u)
    require_reconciled(migrated)
    if migrated["revision"] != HEAD or any(migrated["table_counts"].get(k) != v for k,v in current["table_counts"].items()):
        raise RuntimeError("Migration changed existing record counts; stop before catalogue writes")
    if any(migrated["content_fingerprints"].get(k) != v for k,v in current["content_fingerprints"].items()
           if k != "knowledge_documents"):
        raise RuntimeError("Migration changed existing record values; stop before catalogue writes")
    missing = migrated["knowledge"]["missing_keys"]
    if missing:
        # Use the repository's existing ingestion implementation, only for absent source keys.
        code = """import asyncio, json, sys
from pathlib import Path
from app.services.knowledge_bundle import load_bundle, run
docs=load_bundle(Path('knowledge/starter_corpus.json'))
missing=set(json.loads(sys.argv[1]))
asyncio.run(run([d for d in docs if d.source_key in missing]))
"""
        subprocess.run([sys.executable, "-B", "-c", code, json.dumps(missing)], cwd=BACKEND, env=env,
                       capture_output=True, check=True)
    final = snapshot(u)
    require_reconciled(final)
    if final["revision"] != HEAD or final["knowledge"]["missing_keys"]:
        raise RuntimeError("Post-change verification failed; preserve backup and investigate")
    if any(final["table_counts"].get(k) != v for k,v in current["table_counts"].items()
           if k not in ("knowledge_documents", "knowledge_chunks")):
        raise RuntimeError("Unexpected changed record counts; investigate")
    if any(final["content_fingerprints"].get(k) != v for k,v in migrated["content_fingerprints"].items()
           if k not in ("knowledge_documents", "knowledge_chunks")):
        raise RuntimeError("Catalogue operation changed unrelated record values; investigate")
    emit(final)
    print("Development migration and missing approved catalogue complete; no mandi reimport or fixture transfer.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("inspect", "backup", "apply"))
    p.add_argument("--backup-root", type=Path, default=Path(r"D:\workspace\krishinect-local-release-private"))
    p.add_argument("--backup-dir", type=Path)
    p.add_argument("--manifest-sha256")
    args = p.parse_args()
    u, values = configured_url()
    if args.action == "inspect":
        emit(snapshot(u))
    elif args.action == "backup":
        backup(u, args.backup_root)
    else:
        if not args.backup_dir or not args.manifest_sha256:
            p.error("apply requires the reviewed backup directory and manifest SHA-256")
        apply(u, values, args.backup_dir, args.manifest_sha256)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Never expose provider/DB credential material from subprocess exceptions.
        if isinstance(exc, RuntimeError):
            print("STOP:", str(exc), file=sys.stderr)
        else:
            print("STOP:", type(exc).__name__, "— inspect locally without disclosing credentials", file=sys.stderr)
        raise SystemExit(1) from None
