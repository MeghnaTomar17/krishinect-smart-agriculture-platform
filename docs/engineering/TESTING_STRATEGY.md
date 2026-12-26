# Testing strategy

## Safety principles

- Backend tests must use an explicitly configured disposable PostgreSQL/PostGIS database, `APP_ENV=test`, an explicit disposable acknowledgment, and a separate mutation opt-in.
- Never let tests run Alembic upgrades or seed data against the normal development database.
- Do not run a test suite whose target cannot be established as isolated.
- ML work is owner-reserved; tests may validate existing inference/integration contracts but must not retrain or modify artifacts.
- Record commands and exact outcomes. A mocked adapter test is not a live service integration test.

## Test layers

1. **Unit:** pure validation, business rules, settings, geometry helpers, query helpers, upload inspection, and error mapping.
2. **API integration:** FastAPI request/response, dependency overrides, authorization, and error contracts using isolated dependencies.
3. **Database integration:** disposable PostgreSQL/PostGIS, migrations, constraints, transactions, ownership, spatial queries, and concurrency.
4. **External-service contract:** HTTP adapters with mocked transports plus separate local service-to-service checks.
5. **Frontend:** component/form/state, routing/auth, accessibility, and responsive layout checks.
6. **End-to-end:** approved farmer/buyer workflows against disposable backend, DB, and provider stubs.
7. **Operational:** clean build, Compose, readiness, backup/restore, rollout/rollback, and measured load checks.

## Current inventory and baseline

- Baseline inventory found 14 test files and 49 cases: 29 backend, 13 Crop Recommendation, 7 fertilizer service. Current runs report 49 passed / 2 skipped for backend database-independent security (51 cases), 32 skipped for backend integration, and 14 passed across 5 frontend test files. Existing recommendation-service tests were not rerun in this phase.
- Backend integration tests fail closed unless `TEST_DATABASE_URL` names a database containing both `test` and `disposable`, `KRISHINECT_TEST_DB_DISPOSABLE=YES`, `APP_ENV=test`, and `KRISHINECT_ALLOW_TEST_DB_MUTATION=1`. When the gate is closed, `DATABASE_URL` is set to an unreachable sentinel so no `.env` fallback can connect. A per-test outer transaction/savepoint fixture is prepared to roll back app commits. Without the explicit target, the suite skips before connecting or migrating.
- Current safe backend security run: **49 passed, 2 skipped**. The 2 skips remain the Windows real-event-loop cases. Current backend integration run: **32 skipped** because the disposable target is not configured; no DB connection or migration was attempted.
- Frontend baseline now pins ESLint 9.39.5, typescript-eslint 8.72.2, Vite 6.4.6, and Vitest 5.1.0 alongside React 18.3.1, TypeScript 5.9.3, Node 24.17.0, and npm lockfile v3. Vite was raised from 5 to 6 only because the selected maintained Vitest 5 line requires Vite 6.4+. Lint and test commands are configured. Current frontend run: **5 test files, 14 passed**; latest lint exits 0; build TypeScript check and Vite production bundle pass. Browser and manual accessibility review are unverified; the component axe check excludes color contrast, which requires browser-rendered styles.
- A1/A3/D/E safe regression command `python -m pytest -q security_tests` reported 30 passed, 2 skipped. Creating a real asyncio loop stalls at Windows socket-pair initialization under both Proactor and Selector policies, independent of pytest configuration, plugins, fixtures, or app code. Immediate unit paths use a runner that refuses any coroutine suspension; the two real-loop variants remain in the suite and are skipped on managed Windows unless `KRISHINECT_ENABLE_WINDOWS_ASYNC_TESTS=1` is explicitly set. This is not DB concurrency verification.
- The 2 skipped cases are the retained real-event-loop duplicate-registration and upload-reader tests on managed Windows. The current investigation attributes the hang to Windows loop socket-pair initialization under both Proactor and Selector policies, not pytest configuration or app code. They remain in the suite and are not counted as passing.
- Crop ML service run printed two passing cases but did not complete; it was interrupted after prolonged lack of progress. Do not report the suite as passing.
- Backend DB integration tests safely skip with no disposable target. `npm run lint` and `npm run test` are configured; latest frontend tests report 14 passed and latest lint exits 0. `npm run build` passes. Vite dev server starts on loopback, but the Windows process cannot access its bound socket from PowerShell and the isolated browser times out. Migration validation, live Compose, accessibility review in a real browser, E2E, and visual review remain unverified. Fertilizer service tests have not been independently executed.
- Existing backend adapter tests mock the service boundary and therefore do not prove live ML container integration.

## Weather and analytics additions

- `backend/security_tests/test_weather_contracts.py` validates provider-to-contract mapping, unit validation, malformed payload rejection, disabled-by-default no-network behavior, and fresh/stale cache expiry without network or database access.
- Farm weather ownership and analytics aggregation API checks require the explicitly approved disposable PostGIS test target. Do not run them against the ordinary database.
- Weather and analytics rendered visual/accessibility checks remain open until a local browser preview is reachable. Database-gated skips are not passes.

## GIS additions

- `backend/security_tests/test_gis_validation.py` checks Point/Polygon/MultiPolygon, WGS84 coordinate validation, ring closure/topology rejection, GeoAlchemy SRID, and the compiled PostGIS geography-area expression without a connection.
- Focused GIS suite currently reports **11 passed**, including owner-predicate/result-limit query-shape assertions; this does not validate PostGIS execution or authorization against persisted rows.
- API ownership, import transaction rollback, SQL execution, spatial results, and GiST query-plan checks require the explicitly configured disposable PostGIS test database. No ordinary database connection is allowed.
- FarmMap component behavior should be covered in Vitest; desktop/tablet/mobile map interaction, keyboard workflow, tile behavior, and contrast require a reachable rendered browser.

## Required gates by milestone

- A1: safe error redaction, duplicate registration race, settings/CORS checks, existing auth compatibility.
- A2/A3: static startup hooks/import checks pass; migration upgrade/downgrade and schema comparison still require disposable PostGIS only.
- B–K: domain unit/API/DB/authorization tests; concurrency for order transitions; mock provider failure behavior.
- L: type/build/lint, component and route tests, keyboard/accessibility checks, screenshots at desktop/tablet/mobile widths.
- M/N: CI, vulnerability/dependency checks, query profiling, clean container build, readiness, backup restore and rollback rehearsal.

## Stabilization execution record — 2026-12-12

This record supersedes older test totals above where they differ. No test was run against the development database. The backend integration suite used only `krishinect_test_disposable` on a separate PostgreSQL 18.4/PostGIS 3.6.2 cluster at loopback port 55432. This is an accepted local-only version deviation from the Compose target PostgreSQL 16/PostGIS 3.4; it does not prove compatibility with that target.

| Area | Exact command / setup | Result | Duration and notes |
|---|---|---|---|
| Backend safe regression | From `backend/`: `..\.venv\Scripts\python.exe -m pytest -q -rs security_tests` | 66 passed, 2 skipped | 4.76 s pytest time. Skips are the Windows Proactor socket-pair cases in `test_safe_errors.py` and `test_upload_validation.py`. |
| Closed DB gate | From `backend/`, with disposable opt-ins removed and `APP_ENV=development`: `..\.venv\Scripts\python.exe -m pytest -q -rs tests` | 32 skipped | 0.39 s pytest time. Fixture skipped before migration/connection. |
| Backend integration, default loop | From `backend/`, with all safety variables targeting only the disposable URL: `..\.venv\Scripts\python.exe -m pytest -q -rs tests` | 17 passed, 14 errors, 1 failed | 12.97 s. Fourteen setup errors share asyncpg connection reuse across closed per-test event loops. One test assertion failure is the Mandi crop selection described below. |
| Backend integration, one loop | Same environment: `..\.venv\Scripts\python.exe -m pytest -q -rs -o asyncio_default_fixture_loop_scope=session -o asyncio_default_test_loop_scope=session tests` | 30 passed, 2 failed | 8.19 s. The loop override removed the 14 connection errors. Remaining failures: malformed PNG fixture in `test_crops.py::test_image_upload`; wrong crop chosen by `test_mandi.py::test_mandi_history_and_dashboard`. |
| Alembic | From `backend/`, `DATABASE_URL` set only to the disposable URL: `..\.venv\Scripts\python.exe -m alembic upgrade head`; `..\.venv\Scripts\python.exe -m alembic downgrade base`; `..\.venv\Scripts\python.exe -m alembic upgrade head` | All three passed | 4.70 s, 2.09 s, and 2.36 s respectively. Final revision is `003_domain_integrity_constraints`. |
| Frontend tests | From `frontend/`: `npm.cmd test -- --reporter=default` | 20 passed, 7 files | 9.19 s. React Router future-flag and jsdom canvas notices. |
| Frontend lint | From `frontend/`: `npm.cmd run lint` | Passed, no diagnostics | 25.62 s wall time. |
| Frontend typecheck/build | From `frontend/`: `npm.cmd run build` (`tsc -b && vite build`) | Passed; 171 modules built | 9.37 s. `tsc -b` includes the referenced Node/Vite project. Build updates tracked TypeScript/Vite metadata; recovery checkpoint was verified afterward. |
| Crop inference service | From `ml-services/crop-recommendation/`, existing root Python 3.12 venv, bounded worker-thread environment, fresh `--basetemp`, and `-p no:cacheprovider`: `$env:OMP_NUM_THREADS='1'; $env:OPENBLAS_NUM_THREADS='1'; $env:MKL_NUM_THREADS='1'; $env:LOKY_MAX_CPU_COUNT='2'; ..\..\.venv\Scripts\python.exe -m pytest -q --durations=0 -p no:cacheprovider --basetemp D:\projects-personal\krishinect-smart-agriculture-platform\.pytest-tmp-crop-20261212-a tests` | 13 passed | 4.87 s pytest time. 13,405 NumPy 2.5/joblib shape deprecation warnings and one Starlette/httpx deprecation warning. The temp directory was created for this run and removed afterward. |
| Fertilizer inference service | From `ml-services/fertilizer-recommendation/`, existing root Python 3.12 venv and bounded worker-thread environment: `$env:OMP_NUM_THREADS='1'; $env:OPENBLAS_NUM_THREADS='1'; $env:MKL_NUM_THREADS='1'; $env:LOKY_MAX_CPU_COUNT='2'; ..\..\.venv\Scripts\python.exe -m pytest -q --durations=0 tests` | 7 passed | 3.71 s pytest time. 800 NumPy/joblib shape deprecation warnings and one Starlette/httpx deprecation warning. |

### Confirmed backend integration failure details

- `app/database/session.py::get_engine` creates one global `AsyncEngine` with its default pool. `tests/conftest.py::isolated_test_session` runs in a function-scoped event loop by default. The pool retains an asyncpg connection after pytest closes that loop; subsequent tests fail with `RuntimeError: Event loop is closed` and Proactor transport errors. The session-loop command above verifies that loop scope is sufficient for this local run, but no code/config change was made.
- `tests/test_crops.py::test_image_upload` contains a hand-built PNG whose IDAT CRC is invalid. Pillow correctly rejects it in `app/utils/uploads.py::_decode_image` / `image.verify()`. Use a valid test fixture; do not weaken upload validation.
- `tests/test_mandi.py::test_mandi_history_and_dashboard` selects `categories[0]`. `seed_categories` returns alphabetically sorted categories, so this selects Onion while the Pune/Maharashtra demo rows are for Wheat. The assertion then receives no history points. Select the named Wheat category in a later test-only correction.

### Windows ML test runner note

Un-elevated Starlette `TestClient` startup stalls at Python 3.12 Windows Proactor `_fallback_socketpair()` (`socket.accept`) inside AnyIO's blocking portal. A faulthandler trace confirmed the location. Elevated local execution completed the API tests; this is a managed Windows socket permission/runtime limitation. The model service itself loaded and predicted directly. Existing model hashes matched their manifest/configured checksum before and after testing; no project artifact was retrained or changed. Crop packaging tests fit a tiny synthetic fixture in temporary storage only.

The PostgreSQL test cluster remains running and isolated. Do not repoint tests at the development database. Dropping the disposable database or removing its data directory requires separate explicit authorization.

## Phase 04 continuation verification — 2026-12-13

This section records the current continuation and supersedes older phase-only totals for the checks listed here.

- Backend integration discovery: `python -m pytest -q --collect-only tests` — **56 tests collected**. The attempted feature-suite run was blocked by `tests/conftest.py` before database connection because this process did not have a validated `TEST_DATABASE_URL` and exact safety gates. No `DATABASE_URL` fallback was attempted; no migration or database test ran. Restore the existing disposable-only process environment locally, then run `python -m pytest -q -W error tests` from `backend/` and a repeat `python -m pytest -q tests`. Do not use the ordinary database.
- Database-independent backend security tests: `python -m pytest -q -rs security_tests` — **73 passed, 2 skipped**. The skips are the documented Windows socket-pair cases and are not counted as passes. This run includes new upload-reference path confinement checks.
- Changed Python modules/tests: targeted `python -m py_compile app/services/crop_service.py app/services/message_service.py app/schemas/message.py app/services/notification_service.py app/routers/notifications.py app/utils/uploads.py tests/test_crops.py tests/test_messages.py tests/test_notifications.py security_tests/test_notifications.py security_tests/test_upload_references.py` — passed. PostgreSQL dialect compilation of the JSONB notification synchronization update — passed without connecting to a database.
- Frontend: `npm.cmd test -- --reporter=default` — **34 passed, 12 files**; `npm.cmd run lint` passed; `npm.cmd run build` passed (`tsc -b`, Vite 6.4.6, 176 modules). Existing React Router future-flag and jsdom canvas notices appeared.
- Rendered browser/E2E: not verified. Vite reported ready on loopback, but local PowerShell HTTP and a fresh Edge tab each timed out (`ERR_CONNECTION_TIMED_OUT`). The temporary dev server was stopped. No browser-level test or visual desktop/mobile claim is made.
- ML integrity: the crop model, fertilizer pipeline, and phase-10 fertilizer pipeline SHA-256 values match the already recorded hashes: `CA088012F1A7D7CA19C1C4D4066CA100E6D6004C8296AEEF4F30B3B46184311E`, `D4B13B0453A3949415948671CEA4E7D888A4FB8B47D8311A39F120C7DB542850`, and `8FD9C021EB6456651EC3657A3B39A8CD686879AF4CCB58820E7FE5E6A5A16F10`. No inference/retraining run was needed because ML code/contracts were untouched. Existing owner changes under `ml-services/disease-detection/` were left intact.
- No database schema/model changes occurred in this continuation, so no migration was added or run.

An exploratory repository-wide `python -m compileall -q app tests` also encountered existing syntax errors in untouched scaffold placeholder modules: the assistant, disease-detection, irrigation, price-forecasting, weather-intelligence and yield-prediction clients, plus `app/middleware/auth_middleware.py`, `logging_middleware.py`, `app/utils/helpers.py`, and `validators.py`. The failures are unterminated module docstrings in those files. Targeted compilation of the changed backend files passed; none of these placeholders was edited. The disease-detection worktree remains owner-managed.

### Phase 04 closure follow-up — 2026-12-13

The ten syntax-only placeholder defects listed above were corrected by closing each module docstring before its existing placeholder code. No stub behavior was changed. In-memory compilation of 123 Python files in `backend/app`, `backend/tests`, and `backend/security_tests` passed with zero syntax errors.

Current backend security execution: **73 passed, 2 skipped**; the same Windows asyncio socket-pair tests remain skipped and are not passes. Integration discovery is **56 tests**; the database suite was not run because the process has no validated disposable URL or safety flags. A privileged read-only check confirmed PID 21072 is `postgres.exe` using the exact `D:\krishinect-test-pg18-data` directory and owning a listener on `127.0.0.1:55432`; ordinary sandbox probes cannot observe/reach it. A no-password `psql` check reached PostgreSQL password authentication and failed without a credential, so it executed no SQL. The cluster was not stopped, its PID file was not changed, and no migration/test ran. `postgis.control` declares 3.6.2, but the installed database extension version could not be queried.

Current elevated Windows inference reruns: crop **13 passed** (13,405 NumPy/joblib deprecation warnings and one Starlette/httpx deprecation warning); fertilizer **7 passed** (800 NumPy/joblib deprecation warnings and one Starlette/httpx deprecation warning). Artifact hashes match the recorded crop, fertilizer main, and fertilizer phase 10 hashes. The frontend was unchanged, so prior Phase 04 frontend verification (34 tests across 12 files, lint, `tsc -b`, and build) remains applicable. No rendered browser verification is claimed.

## Phase 03 verification — 2026-12-13

The integration suite now discovers **49 tests** after adding authentication lifecycle coverage. From `backend/`, with `TEST_DATABASE_URL` pointing only to `krishinect_test_disposable`, `APP_ENV=test`, `EMAIL_PROVIDER=memory`, `KRISHINECT_ALLOW_TEST_DB_MUTATION=1`, `KRISHINECT_TEST_DB_DISPOSABLE=YES`, and a fresh process-local test JWT secret:

- `..\.venv\Scripts\python.exe -m pytest -q -W error tests` — **49 passed**.
- `..\.venv\Scripts\python.exe -m pytest -q tests` — **49 passed** on repeat.
- `..\.venv\Scripts\python.exe -m pytest -q -rs security_tests` — **72 passed, 2 skipped**. Existing skips are the Windows Proactor/socket-pair event-loop cases in `security_tests/test_safe_errors.py` and `security_tests/test_upload_validation.py`; not counted as passes.
- `..\.venv\Scripts\python.exe -m alembic downgrade 003_domain_integrity_constraints`, followed by `..\.venv\Scripts\python.exe -m alembic upgrade head` and `alembic current` — passed, final revision `004_auth_lifecycle`.
- From `frontend/`, `npm.cmd test -- --reporter=default` — **27 passed, 9 files**; `npm.cmd run lint` — passed; `npm.cmd run build` — passed (`tsc -b`, Vite 6.4.6, 176 modules).

Auth-only concurrent refresh testing verified that PostgreSQL serialization permits one rotation, treats the second use as replay, and revokes sessions. The access-refresh coordinator is tested for one shared refresh across parallel requests, one retry, and terminal expiry cleanup. UI recovery tests cover missing/fragment links, mismatched reset passwords, and the generic forgot-password response. Existing React Router future-flag and jsdom canvas notices appeared in the frontend run; integration `-W error` emitted no warnings. Real SMTP, secure-cookie HTTPS proxy behavior, cross-tab refresh coordination, PostgreSQL 16/PostGIS 3.4 compatibility, and production deployment are not verified. No development DB was used.

### Stabilization closure supplement — 2026-12-12

The failure rows above are the historical pre-fix baseline and are superseded by this supplement. Database-independent backend verification from `backend/` remains `..\.venv\Scripts\python.exe -m pytest -q -rs security_tests`: **66 passed, 2 skipped**. Integration tests used the existing isolated disposable URL and all safety gates; no development URL was used. Current discovery remains **32 tests**: `..\.venv\Scripts\python.exe -m pytest -q tests` passed **32/32 twice**, and `..\.venv\Scripts\python.exe -m pytest -q -W error tests` passed **32/32**. Marketplace plus Mandi suites passed **9/9**, and each formerly failing test passed independently. Warning-strict execution exposed and then verified the fix for Alembic's legacy separator warning (`path_separator = os` in `backend/alembic.ini`); no warnings were emitted in the final strict integration run. Test engines now use `NullPool`, are disposed on their owning event loop after session close and transaction rollback, while the production engine retains normal pooling and is disposed by FastAPI shutdown lifespan. The upload test writes to a uniquely created and automatically cleaned temporary directory beneath the test working directory, avoiding the elevated Windows host-temp ACL issue. The two existing Windows asyncio socket-pair cases remain skipped and are not counted as passes. See `IMPLEMENTATION_LOG.md` for defect evidence, changed symbols, and remaining compatibility limitations. These stabilization corrections did not change frontend API contracts or ML implementation/artifacts; prior frontend and inference results remain the applicable verification results.
