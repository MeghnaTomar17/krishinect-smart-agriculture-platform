# KrishiNect repository audit

**Baseline date:** 2026-11-14\
**Scope:** current checkout, source and documentation review; no live database or production access.\
**Classification:** `COMPLETE_AND_VERIFIED`, `IMPLEMENTED_UNVERIFIED`, `PARTIALLY_IMPLEMENTED`, `MISSING`, `BROKEN`, `BLOCKED_BY_MANUAL_ACTION`.

This audit was refreshed on 2026-11-13 against the current working tree. Existing changes and untracked files were preserved; no reset, cleanup, or force checkout was performed.

## Executive assessment

KrishiNect is an early MVP with working slices for authentication, profiles, crop listings, mandi queries, farm geometry, messaging, provider-gated weather, farmer analytics, and Crop/Fertilizer Recommendation integrations. It is not production-ready. Database-backed GIS verification, farm crop/soil/activity history, purchase lifecycle, full notification lifecycle, rendered accessibility, and operational readiness remain incomplete or unverified.

The root [`roadmap.md`](../../roadmap.md) is authoritative. [`docs/roadmap.md`](../roadmap.md) is now a concise status snapshot linked to that roadmap, not a competing phase structure.

## Checkout and evidence boundaries

- Existing modifications were present in backend models, routers, schemas, services, utilities, requirements, backend test fixtures, a frontend type, and TypeScript build metadata. `backend/uploads/listings/` was untracked. These were preserved.
- No production/API listener was used. On the current follow-up, Vite reported ready on `127.0.0.1:5173`, but a local PowerShell HTTP request was denied by Windows socket permissions and the isolated browser timed out. No desktop/tablet/mobile rendered inspection was performed.
- The current backend integration suite reported `32 skipped`: the fixture requires a PostgreSQL async URL naming a DB containing both `test` and `disposable`, `KRISHINECT_TEST_DB_DISPOSABLE=YES`, `APP_ENV=test`, and `KRISHINECT_ALLOW_TEST_DB_MUTATION=1`. Those settings were not provided, so no database connection, migration, or seed ran. A pure helper and unsafe-configuration tests exercise this gate.
- The crop ML tests were attempted in isolation. Two tests reported passing before the run stopped making progress; it was interrupted after roughly 2.5 minutes. No full-suite result is claimed.
- Current verification reports 66 passed and 2 skipped in backend database-independent security tests, 32 skipped backend integration cases, and 20 passed frontend tests. GIS validation includes 11 database-free geometry/ownership-query-shape/SQL-expression tests; the FarmMap page has create-boundary and axe-state checks. The Windows real-event-loop cases remain skipped. Immediate-await unit paths use a constrained no-loop driver; real asyncio/DB integration remains unavailable.
- No live database schema, production service, cloud account, or external provider was contacted.
- A repository-wide Python AST scan found 10 remaining syntax-invalid placeholder modules. The two notification modules were repaired and are now intentionally imported/registered. Remaining impact is assessed in [Placeholder module impact](#placeholder-module-impact); none of the remaining broken modules is imported by the registered app path.

## Architecture

The implemented request path is React/TypeScript SPA → FastAPI routers → service classes → SQLAlchemy ORM → PostgreSQL/PostGIS. Crop and fertilizer recommendations use standalone FastAPI inference services called over HTTP. The backend has no repository layer even though the root architecture specifies Router → Service → Repository/ORM. Services issue ORM queries directly. Frontend feature code is page/hook/service organized, but the design system and shared component layer are thin.

### Feature classification

| Feature | Classification | Evidence and gap |
|---|---|---|
| Farmer/buyer registration, login, profile, role checks | `PARTIALLY_IMPLEMENTED` | `backend/app/services/auth_service.py`, `backend/app/core/security.py`, `backend/app/core/dependencies.py`; no refresh/revocation, verification, reset, throttling, or admin lifecycle. |
| Marketplace listings | `PARTIALLY_IMPLEMENTED` | `backend/app/routers/crops.py`, `backend/app/services/crop_service.py`, frontend marketplace pages; no orders, negotiation, favourites, ratings, or purchase completion. |
| Mandi read/query | `PARTIALLY_IMPLEMENTED` | `backend/app/services/mandi_service.py`, `backend/app/routers/mandi.py`; development records are seeded from fixed examples, not a traceable live feed. |
| Farm GIS | `PARTIALLY_IMPLEMENTED` | Owner-scoped Point/Polygon/MultiPolygon validation, derived boundary area, bounded spatial endpoints, paging/import, React Leaflet boundary drawing/display are implemented. PostGIS execution and rendered/browser review remain unverified; see `engineering/GIS_GAP_ANALYSIS.md`. |
| Messaging | `PARTIALLY_IMPLEMENTED` | `backend/app/services/message_service.py` now batches thread/message reads and supports keyset history pagination; database-backed query/authorization verification remains open. |
| Notifications | `PARTIALLY_IMPLEMENTED` | Registered recipient-scoped in-app list/read API and message-received event write on the message transaction; no preferences, delivery queue, retention policy, or external delivery. |
| Analytics | `PARTIALLY_IMPLEMENTED` | Farmer listing activity/status, unit-separated availability, farm summary and mandi summaries use existing records; no completed order/sales metrics or buyer history models. |
| Crop Recommendation | `IMPLEMENTED_UNVERIFIED` | Artifact validation, service, API, adapter, and UI exist under `ml-services/crop-recommendation/`, backend, and frontend. Current full tests and deployed inference were not verified; architecture docs contradict code. |
| Fertilizer Recommendation | `IMPLEMENTED_UNVERIFIED` | Verified-artifact inference service, backend adapter, API, and UI exist under `ml-services/fertilizer-recommendation/`, backend, and frontend. Live Compose integration was not verified. |
| Weather | `PARTIALLY_IMPLEMENTED` | Non-ML provider-backed current/forecast/farm API and UI exist; provider remains disabled pending license/config decision. Rendered review remains open. |
| Yield, price prediction, pest/disease, irrigation, assistant/RAG | `MISSING` | Placeholder directories/docs only; no operational inference/application workflows. Additional ML development is owner-reserved. |
| Admin portal | `MISSING` | `RequireAdmin` provides a tested role guard; admin routes, policy, workflows, and UI do not exist. |
| CI/CD and production deployment | `MISSING` | Dockerfiles and local Compose only; no CI workflows, deployment pipeline, monitoring, backup/restore, or release evidence. |
| Backend error safety | `IMPLEMENTED_UNVERIFIED` | A1 redacts validation values, returns generic unexpected errors, only logs exception type, and allowlists safe HTTP detail strings; token-like details are replaced. JWT/CORS configuration is stricter and duplicate-email conflicts map to 409. Twenty-one database-independent checks pass; two real-event-loop variants are intentionally skipped on managed Windows unless explicitly enabled. True DB concurrency remains unverified. |
| Application startup data/migration isolation | `IMPLEMENTED_UNVERIFIED` | A2 removed migrations/seeding from app startup. No app startup/shutdown handlers or migration/seed imports remain; explicit Alembic and seed commands are separate. A static startup regression passes; no DB was connected. |
| Listing image upload validation | `IMPLEMENTED_UNVERIFIED` | D uses bounded chunk reads, MIME/decoded format matching, 20-megapixel limit, single-frame image verification, metadata-free pixel copies, and atomic writes with temp-file cleanup. Six synchronous upload checks pass, including bounded reads on in-memory files, sanitized disk save, atomic publication and failed-publish cleanup. Disk-spooled/ASGI upload behavior remains unverified. Static retrieval is public and storage/retention policy remain open. |

## Backend, API, and security findings

- Routers are mostly thin; business/data code lives in services, but services query ORM models directly. Repository abstraction is absent.
- API versioning exists at `/api/v1`. `docs/api-documentation.md` now reflects current registered paths, including `/crops/listings`; incomplete workflows and response schema coverage remain.
- Authentication uses bcrypt via Passlib and signed JWT access tokens. No refresh/revocation, password reset, email verification, or login throttling exists.
- Validation errors return a generic response without serializing request values. Unknown HTTP error details also become generic unless they match a safe fixed-message allowlist. Unexpected exception logging includes only the exception class.
- Baseline JWT configuration had a predictable fallback secret. A1 makes the secret required and at least 32 characters; production CORS rejects localhost and wildcard origins.
- Registration prechecked email but did not translate concurrent unique-email conflicts. A1 adds rollback and conflict mapping.
- Upload handler now enforces capped chunk reads and validates decoded images (Milestone D); disk-spooled ASGI reads, public static retrieval policy, and abandoned/replaced-file retention remain open; in-memory cap and temp cleanup are tested.
- Ownership checks exist for listing/farm CRUD and notification list/read. No order or admin workflows/endpoints exist.
- No rate limiting or security headers are configured.

## Database and GIS findings

- PostgreSQL/PostGIS, UUID primary keys, foreign keys, three Alembic revisions, and a GiST farm geometry index exist.
- Main ORM enum declarations now use the named native PostgreSQL types established in revision 001 and serialize matching values. Runtime/autogenerate consistency remains unverified without disposable PostGIS.
- Revision 003 and ORM metadata now include checks for positive listing price/quantity and ordered nonnegative mandi price ranges. Soft deletion is absent; audit timestamps are incomplete across models. Composite indexes for query workloads remain unprofiled.
- API startup has no migration/seed event hooks, lifespan, or imports. Development seed commands remain explicit; their DB behavior was not executed. Demonstration mandi data must never be presented as live market data.
- GIS accepts arbitrary geometry/coordinate structure and converts it without complete validity or CRS checks. UI manages points only; no spatial-query APIs or polygon drawing.

## Frontend findings

- Current routes cover auth, dashboards, listings, mandi, farm map, messages, notifications, profile, recommendation pages, farmer analytics, and provider-gated farm weather. Farmer/buyer dashboards use supported API data; purchase requests, saved listings, sales/order summaries, and admin workflows remain unavailable because no APIs or approved business rules exist.
- `frontend/src/index.css` defines color/type/spacing foundations, responsive shell styles, and marketplace/dashboard layouts; `DashboardLayout.tsx` provides a keyboard-dismissable mobile drawer, role-aware links, and skip-to-content. Marketplace browsing, owner edit/status management, and listing detail use existing API contracts. The production build passes; rendered browser review remains blocked.
- `PriceChart.tsx` is a wrapper, not a chart. `Analytics.tsx` is a TODO screen. Many shared components and hooks are placeholders.
- Recommendation pages have useful labels, loading/error states, and limitations; accessibility and responsive quality across the full app are unverified.
- No route-level lazy loading or E2E workflow is configured. ESLint 9 with TypeScript-aware rules, Vitest 5, Testing Library, and axe-core component checks are configured; current source tests pass. Vite 5 was raised to 6.4.6 for the maintained Vitest 5 compatibility floor; React 18 and TypeScript 5 were retained. The Windows process can start Vite, but local socket permissions prevent browser verification.

## ML boundary and limitations

Both existing recommendation models remain owner-maintained and are outside implementation scope. Their current integrations are HTTP-only and preserve the separate service boundary. Crop docs record a structured balanced 2,200-row/22-class dataset and macro-F1 0.996966; fertilizer docs record 4,513 rows, five districts, and held-out accuracy 0.954596. These are development-dataset results, not field validation. The cited raw datasets were not in the file inventory. Neither independent geographic validation nor production monitoring is established. No ML artifacts, notebooks, datasets, or model logic are to be changed.

## Infrastructure and documentation findings

- `infrastructure/docker-compose.yml` is a development stack with fixed local DB credentials, PostGIS, backend, frontend, and fertilizer inference service. Production topology, secrets, TLS, CI/CD, backup/restore, monitoring, and load evidence are absent.
- Backend README, root README, database/API docs, crop architecture doc, and deployment docs contained stale claims at baseline; the reviewed root/backend/API/deployment documentation has since been reconciled with current implementation. Remaining audit gaps are enumerated in this report and the implementation log.
- No cycle was confirmed in manual import review. Dead/placeholder code includes notification modules, unused frontend hooks/helpers and chart/component shells.

## Implementation since baseline

- **A1:** validation errors never serialize submitted values; unexpected errors are generic and logs omit messages; unrecognized HTTP detail strings are now generic while a safe fixed-message allowlist preserves known route errors. Required JWT secret, strict CORS, and duplicate-email race translation remain. Nine A1 checks pass using an immediate-await runner for mocked DB calls. Real DB race behavior is unverified because even bare `asyncio.new_event_loop()` stalls during Windows socket-pair initialization under both Proactor and Selector policies.
- **A2:** no startup/lifespan migration or seed hook/import exists; seed CLI enforces explicit development mode for demo prices. The test fixture is mutation-gated. Startup AST/handler checks pass; the backend integration suite safely skipped all 29 tests with no target configured.
- **A3:** models match migration enum type names and values; revision 003 adds named listing price/quantity and mandi range constraints, matching ORM metadata. Downgrade drops those constraints in reverse order. Existing rows violating a check will block upgrade transactionally; validation requires disposable PostGIS. Migrations 001/002 were not rewritten. Audit timestamps, retention policy, and workload-based compound indexes remain open.
- **D:** upload handler performs bounded reads, MIME/decoded-format checks, pixel and animation limits, metadata-free pixel copying, randomized filenames, atomic publication, and temporary cleanup. Six upload unit cases pass, including in-memory size cap and atomic-failure cleanup. Disk-spooled ASGI reads are unverified. Farmer authorization is enforced on upload; `/uploads` retrieval is public static content. No storage retention or cleanup system exists.
- **E:** message-history keyset pagination preserves the JSON-array API response and uses exposed cursor headers; thread summaries and message display names are batched, with a load-older UI. In-app `message.received` notifications are written in the message transaction and exposed through recipient-scoped list/read endpoints and a screen. Mock query-shape tests pass; DB query plans and integration authorization remain unverified. Preferences, retention, delivery queues, and external channels remain absent.
- **L foundation:** introduced design tokens, responsive application shell, accessible mobile navigation/skip link, shared Card/Button/FormField primitives, and redesigned login/registration screens without API changes. `npm run build` passes. Responsive screenshots and manual accessibility inspection are not yet available.

## Placeholder module impact

The 10 files below fail AST parsing, but import-reference search across backend app/tests/security tests and frontend found no code/test/UI reference to them. `app.main` imports successfully through the passing safe regression tests, and none is in its router registration list. Their severity is **P2 dormant broken modules**: no current application startup/request impact, but any future direct import will fail. The two notification modules were repaired as part of E and are now imported and registered.

| Files | Intended feature | Runtime/import impact | Disposition |
|---|---|---|---|
| `app/middleware/auth_middleware.py`, `app/middleware/logging_middleware.py` | Optional auth and logging ASGI middleware | Not registered or imported; docs only | Defer until middleware is designed and tests exist |
| `app/utils/helpers.py`, `app/utils/validators.py` | General helpers and validators | No references found | Defer until a concrete caller requires them |
| `app/ai_modules/ai_assistant/client.py`, `disease_detection/client.py`, `irrigation_engine/client.py`, `price_forecasting/client.py`, `weather_intelligence/client.py`, `yield_prediction/client.py` | Future external inference clients | No references found; no ML integration code path | Leave owner-reserved AI/ML boundaries untouched |

## Dependency-aware implementation backlog

1. **A1 Secure API errors/auth race/configuration** (P0) → A2 startup/migration and seed isolation (P0) → A3 model/migration/constraint design (P0).
2. **D secure uploads** has an implemented, partially verified slice. B authentication lifecycle and C marketplace rules proceed subject to their dependencies; B4 messaging query/pagination and B5 in-app notifications can proceed after safe persistence contracts.
3. **F GIS schema/rules** and **G traceable mandi data**; C frontend design system and screen overhaul proceeds against stable API contracts.
4. **H weather provider interface** and **I analytics** after data provenance/workflow definitions. Preserve, do not extend, existing ML; separately verify existing integrations (D1). Further model work is owner-reserved.
5. **K admin** after role/audit foundations; **M tests/security/performance** across workflows; **N deployment/operations** after release gates pass.

Business decisions (order states, payment scope, geometry policy, design direction) and credentials/data acquisition are tracked in [`MANUAL_ACTIONS.md`](../../MANUAL_ACTIONS.md). Detailed work packages and acceptance criteria are in [`IMPLEMENTATION_LOG.md`](IMPLEMENTATION_LOG.md).
