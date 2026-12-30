"""Run exactly the accepted backend inventory; integration is hosted-CI-only."""
from __future__ import annotations

import argparse
from contextlib import closing
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET


BACKEND = Path(__file__).resolve().parents[1] / "backend"
BLOCKED = "postgresql+asyncpg://blocked:blocked@127.0.0.1:1/blocked"
CI_URL = "postgresql+asyncpg://krishinect_test:ci-only-ephemeral@127.0.0.1:55433/krishinect_test_disposable"


def verify_ci_database() -> None:
    from sqlalchemy.engine import make_url
    import psycopg2

    if not (os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted" and sys.platform == "linux"):
        raise SystemExit("Integration requires a GitHub-hosted Linux runner.")
    if os.environ.get("TEST_DATABASE_URL") != CI_URL:
        raise SystemExit("Unexpected disposable CI database URL.")
    url = make_url(CI_URL)
    with closing(psycopg2.connect(host=url.host, port=url.port, dbname=url.database,
                          user=url.username, password=url.password, connect_timeout=5,
                          options="-c default_transaction_read_only=on")) as conn:
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT current_database(), current_user, inet_server_port(), "
                            "current_setting('server_version'), postgis_lib_version(), "
                            "current_setting('transaction_read_only'), to_regclass('public.alembic_version')")
                db, role, port, pg, gis, read_only, revision = cur.fetchone()
                if (db, role, port, read_only, revision) != ("krishinect_test_disposable", "krishinect_test", 5432, "on", None):
                    raise SystemExit("Database identity or fresh schema check failed.")
                if pg.split('.')[0] != "18" or gis.split('.')[:2] != ["3", "6"]:
                    raise SystemExit("Unexpected PostgreSQL/PostGIS release family.")
                cur.execute("SELECT tablename FROM pg_tables WHERE schemaname='public'")
                if {r[0] for r in cur.fetchall()} - {"spatial_ref_sys"}:
                    raise SystemExit("CI database is not fresh.")
                print(f"Verified fresh disposable CI database: PostgreSQL {pg}, PostGIS {gis}", flush=True)
        finally:
            conn.rollback()


def verify_report(path: Path, expected: int) -> None:
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    counts = {name: sum(int(s.get(name, "0")) for s in suites)
              for name in ("tests", "failures", "errors", "skipped")}
    if counts != {"tests": expected, "failures": 0, "errors": 0, "skipped": 0}:
        raise SystemExit(f"Unexpected verification inventory: {counts}")
    print(f"Verified {expected} passing cases; zero failures, errors or skips.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=("security", "integration"))
    args = parser.parse_args()
    if os.environ.get("PYTEST_ADDOPTS") or sys.flags.optimize:
        raise SystemExit("Unexpected pytest overrides or optimized assertions.")
    env = os.environ.copy()
    for name in ("TEST_DATABASE_URL", "KRISHINECT_ALLOW_TEST_DB_MUTATION", "KRISHINECT_TEST_DB_DISPOSABLE"):
        env.pop(name, None)
    env.update(APP_ENV="test", DATABASE_URL=BLOCKED, EMAIL_PROVIDER="memory",
               JWT_SECRET_KEY="ci-only-synthetic-jwt-key-not-for-production-0123456789",
               GOOGLE_OAUTH_ENABLED="false", AUTH_COOKIE_SECURE="false",
               WEATHER_PROVIDER="disabled", MANDI_SYNC_ENABLED="false", MANDI_OGD_API_KEY="",
               MANDI_INDIA_API_QUALIFIED="false")
    for name in ("ML_CROP_RECOMMENDATION_URL", "ML_FERTILIZER_RECOMMENDATION_URL", "ML_DISEASE_DETECTION_URL",
                 "ML_YIELD_PREDICTION_URL", "ML_IRRIGATION_ENGINE_URL", "ML_PRICE_FORECASTING_URL"):
        env[name] = "http://127.0.0.1:1"
    suite, expected = "security_tests", 320
    if args.suite == "integration":
        verify_ci_database()
        env.update(TEST_DATABASE_URL=CI_URL, KRISHINECT_ALLOW_TEST_DB_MUTATION="1", KRISHINECT_TEST_DB_DISPOSABLE="YES")
        suite, expected = "tests", 104
    with tempfile.TemporaryDirectory(prefix="krishinect-ci-") as temp:
        report = Path(temp) / "results.xml"
        subprocess.run([sys.executable, "-B", "-m", "pytest", suite, "-q", "-W", "error", "--tb=short", "-rs",
                        f"--junitxml={report}"], cwd=BACKEND, env=env, check=True)
        verify_report(report, expected)


if __name__ == "__main__":
    main()
