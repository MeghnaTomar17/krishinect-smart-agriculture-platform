# Backend integration tests

These tests use PostgreSQL/PostGIS, run Alembic migrations, and seed reference/demo data. They are gated by the autouse fixture in conftest.py.

To run them, configure `TEST_DATABASE_URL` as a `postgresql+asyncpg://` URL for a disposable database whose parsed name contains both `test` and `disposable`, set `KRISHINECT_TEST_DB_DISPOSABLE=YES`, set `APP_ENV=test`, and separately set `KRISHINECT_ALLOW_TEST_DB_MUTATION=1`. The fixture migrates only that URL and wraps every test in a rollback transaction with savepoints for app commits. Without all four environment settings and the URL/name checks, the suite skips before migrations or inserts and replaces `DATABASE_URL` with an unreachable sentinel so `.env` cannot be used as fallback.

Do not point TEST_DATABASE_URL at a development or production database. The fixture never infers that the normal DATABASE_URL is safe.

Database-independent security, upload, and ORM contract tests live in `backend/security_tests/` and run with:

```powershell
python -m pytest -q security_tests
```

The two await-only unit paths use an immediate-coroutine runner limited to `AsyncMock` and in-memory upload objects. They do not verify true event-loop, threadpool, ASGI, or database concurrency behavior. In this managed Windows environment, even bare `asyncio.new_event_loop()` stalls during socket-pair initialization. Full integration tests still require a working async runtime and explicitly provisioned disposable database.

Run the isolated integration suite with `python -m pytest -q tests`; without all four database/test-mode settings above, its 32 cases skip before connecting. On 2026-11-14, all 32 skipped through the closed safety gate; no database connection was attempted.
