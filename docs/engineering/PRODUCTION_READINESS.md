# Production readiness checklist

**Current assessment: NOT READY.** No production deployment, live database verification, or external-service validation has been performed.

## Current milestone evidence

- A1: nine synchronous regression checks pass, including generic handling of unknown HTTP detail strings; mocked duplicate-key recovery passes; the retained event-loop variant skips on managed Windows unless explicitly enabled. True DB concurrency remains unverified because Windows asyncio loop creation stalls at socket-pair initialization.
- A2: API startup migration/seed hooks removed; integration tests fail closed and safely skipped because no disposable database was configured.
- A3: ORM enum/check contracts and Alembic revision chain pass static verification; revision 003 has not been applied.
- D: upload path has bounded reads, decoded format validation, pixel/animation caps, metadata-free re-encoding, randomized names, atomic writes, and temporary cleanup. Six synchronous upload tests pass, including size cap and atomic cleanup on in-memory file paths; real event-loop and disk-spooled paths plus storage policy remain open.
- E: message pagination and query batching are implemented in code with database-independent query-shape tests; transactional in-app message notifications are implemented, while DB integration, preferences, retention, and delivery remain open.
- L foundation: design tokens, responsive authenticated shell, accessible navigation controls, auth screens, and shared primitives are implemented; production build passes. Rendered visual review and broader accessibility checks remain open.
- GIS: Point/Polygon/MultiPolygon request validation, owner-scoped detail/page/import/spatial routes, and PostGIS geography area computation are implemented with no schema change. Eleven database-free GIS checks pass. All PostGIS route, ownership, import transaction and query-plan behavior remains unverified until the disposable database gate is configured. FarmMap supports point placement, simple polygon drawing/replacement, MultiPolygon display, paging, import/export and layer switches; browser rendering remains blocked.

## Code and security

- [ ] Safe validation and exception responses; no sensitive values in responses or logs (A1 in progress).
- [ ] Explicit production secret validation and origin allowlist (A1 in progress).
- [ ] Auth lifecycle, revocation, throttling, abuse controls and admin policy.
- [ ] Upload unit regressions pass for in-memory size caps and atomic write cleanup. Disk-spooled/ASGI path, storage policy, public retrieval decision, and retention review remain open.
- [ ] Static checks confirm ordinary API startup has no migration/seed hooks or imports. Live migration and explicit seed behavior still need isolated database validation (A2 incomplete).
- [ ] Ownership, audit and business invariants enforced at service and database layers.
- [ ] Security review and dependency vulnerability checks.

## Database and API

- [ ] ORM/migration schema comparison and enum consistency (A3 pending).
- [ ] Forward migrations tested on a disposable PostGIS database.
- [ ] Required constraints, indexes, timestamps, deletion and retention policy.
- [ ] Documented, stable versioned API contracts and error format.
- [ ] Pagination and query profiling for all potentially large collections.

## Product workflows

- [ ] Complete farmer/buyer marketplace request/order flow.
- [ ] Messaging pagination and initial in-app notifications are implemented; verify with disposable PostGIS and complete notification policy/delivery.
- [ ] Validated farm boundaries and spatial-query workflows.
- [ ] Traceable mandi source/freshness; no fabricated/live-ambiguous values.
- [ ] Real analytics, weather provider behavior, and secure admin portal.
- [ ] Existing Crop/Fertilizer integrations independently verified and preserved.

## Frontend and quality

- [ ] Design system and shell foundation implemented; remaining authenticated screens and complete route coverage.
- [ ] Desktop/tablet/mobile rendering reviewed; no horizontal overflow.
- [ ] Keyboard, screen-reader, focus, contrast and accessibility checks.
- [ ] Frontend unit/E2E tests and backend integration tests pass in isolated environments.
- [ ] ML adapters distinguished from mocked and live inference tests.
- [ ] Performance measured and budgets/SLOs documented.

## Operations

- [ ] Environment separation, validated configuration, CI quality gates.
- [ ] Explicit migration job; clean reproducible image and Compose validation.
- [ ] Health/readiness, structured logs, metrics/alerts and runbooks.
- [ ] Backup and restore rehearsal; rollback plan validated.
- [ ] TLS, secrets management, deployment review, incident ownership and release approval.

No item should be marked ready based only on code presence or documentation claims. Record evidence, command, date, and environment when completing each gate.

## Post-Claude checkpoint reconciliation - 27 December 2026 IST

The historical checklist above predates R01 and Claude's merged platform. Current stabilization is closed at functional smoke and automated regression level, not deployment readiness: 113 security + 95 real disposable DB + 60 frontend = 268 distinct passing platform cases; DB passed twice (83.63s / 81.94s), TypeScript/ESLint/build passed. Owner smoke confirmed authentication/session, farms/fields/history, M01/M02, marketplace/messaging, unavailable-service handling and knowledge insufficient-evidence state. See POST_CLAUDE_INTEGRATION_AUDIT.md section 14 and POST_CLAUDE_BROWSER_ACCEPTANCE.md section 4 for limitations, including unreported individual browser assertions. Do not repeat verified tests solely for documentation.

Original release checklist remains mandatory. Live provider/corpus, real market data, premium UI redesign, comprehensive responsive/accessibility, M03-M06 integration, production security, migration/restore, observability and deployment gates remain pending. G2-G5 not accepted. No production access, deployment, training, or release approval. Next: M04 artifact verification as separate qualification checkpoint.

## Overnight integration checkpoint — 28 December 2026 IST

Current main baseline `776e68f`, uncommitted checkpoint. See [OVERNIGHT_EXECUTION_REPORT.md](OVERNIGHT_EXECUTION_REPORT.md) for full F01–F27/R00–R10/G1–G5 matrix, actual test counts, remaining gaps and exact owner sequence. Owner's prior 97-case DB run was 93 passed / 4 failed in 182.41s; isolated test scopes corrected without deleting persistent acceptance data. New M04/M05 farmer-only versioned adapters and UI provide constrained historical yield and qualified single-site untrained measured-moisture persistence, optional private field history, readiness and explicit unavailable/save-failure behavior. No M03–M05 artifact changes, M06 unchanged during this checkpoint. New weather fresh-cache/invalid-timezone and mandi literal-location regressions corrected. Actual current warning-strict backend 161 passed / 2 explicit managed-Windows skips, 4.14s; 99 integration tests collected, execution pending credentials and gates; current TypeScript passed, M04 standalone 9 passed (3.88s; one existing Starlette warning); real local M03/M04/M05 standalone HTTP 200/422 evidence as recorded. Current frontend unit/lint/build blocked by execution reviewer due to unsolicited telemetry; no bypass, no actual current browser acceptance. Guarded DB verification now expects 99 exact passing tests twice, script verifies isolated identity each pass; guarded browser startup explicitly pins all five ML services to loopback. No DB access, training, repeated held-out evaluation, Git write, push or deployment. G1 historical acceptance remains, current regression pending; G2–G5 not accepted. All six modules mandatory, F01–F27/R00–R10 intact. Next owner task: run `scripts/verify_disposable_integration.ps1`, frontend checks, then PC01–PC12 / D01–D07 / Y01–YI04 with actual per-case evidence. M06 expanded source qualification and missing upstream 2025 remain separate blockers; see module `README_V2.md`. Live provider, real mandi/corpus and full premium UI/release gates remain open.

## Current owner database closure — 28 December 2026 IST

Current 99-case database integration suite passed twice warning-strict (161.24s / 171.43s), no failures, errors or skips, verified isolated PostgreSQL 18.4/PostGIS 3.6.2, identity and gates passed, credentials cleared. Four prior fixture failures resolved. No database rerun needed for frontend-only corrections. Final frontend 72-case inventory, lint/build and browser acceptance pending; see M01_M05_BROWSER_ACCEPTANCE.md. No broader production approval.

## Owner final frontend acceptance — 28 December 2026 IST

Owner final verification completed: **72/72 Vitest tests passed across 20/20 files in 14.79 seconds**; TypeScript passed; ESLint passed with **zero warnings**; production build passed in **2.40 seconds**. Main JS bundle reduced from 565.48 KB to 285.14 KB (49.57%); gzip from 170.90 KB to 89.67 KB (47.53%). Lazy-loaded route chunks generated successfully; prior oversized-chunk warning absent. Existing non-blocking jsdom canvas diagnostic remains; not an ESLint warning or failure. Both original M03 assertion failures and all five new asynchronous lifecycle tests passed in the full suite. Database acceptance remains complete: 99 passed twice (161.24s / 171.43s), zero failures/errors/skips, verified disposable identity, safety gates and credential cleanup. Current automated platform acceptance: 161 backend security passed with two explicit managed-Windows skips, 99 integration passed, 72 frontend passed (332 distinct passing platform cases, not counting repeat runs); owner current frontend and DB evidence, agent current security evidence. Do not repeat completed automated tests absent relevant changes. Final current frontend and database acceptance are complete, superseding earlier blocked/pending statements. Next exact task: execute guarded seven-terminal startup and ordered real-account M01–M05 browser workflow in [M01_M05_BROWSER_ACCEPTANCE.md](M01_M05_BROWSER_ACCEPTANCE.md); record actual per-case observations and upstream HTTP correlation only if seen. Overall platform acceptance remains open; no G1 current browser or G3 acceptance asserted; M06, live provider/source/corpus, UX and deployment dependencies retained. No application, ML, database or Git changes in this documentation-only update; no further optimization or unrelated work before browser acceptance.

29 December 2026 IST - Approved development data publication completed (owner execution plus independent managed read-only readback). Backup `development-20261229T172847766967Z` (1,213,230 bytes), archive SHA-256 `015130c4b1f01f50e32de95e6bae5cd15ce80fff6a36e7fb1913049490c1b96b`, manifest SHA-256 `1a2e6dc2b4e520da468de54fa9bd096076a7f36f3454a9e466cde653a75c7170`. Private evidence `approved-catalogue-publication-v1.json`, SHA-256 `1344c6331f224e4ba70e388b622a5e2b62acaea97eb37958b4dc29fd45ea353d`, PASS. Retained snapshot import `f16eeea6-d2f5-42d1-8486-a2d64f8afda7`: 14,141 inserted, 0 updated/unchanged/rejected, exact subsequent read-only parity 14,141, existing rows preserved, no provider calls or fake live-sync events. Development identity independently read back: `krishinect` / `postgres`, loopback port 5432, PostgreSQL 18.4/PostGIS 3.6.2, read-only transaction, revision `014_google_oidc`. 30,341 official prices (16,200 Dec 28 + 14,141 Dec 29), five preserved legacy observations, 30,346 total, no duplicate keys; 283 categories including 277 mandi-only; 39 existing users; 35 approved knowledge documents and 55 chunks (20 new single-passage resources), original documents untouched. Service-level read-only source status: official AGMARKNET/data.gov.in attribution via India API; latest observation Dec 29, last successful import 29 Dec 23:00:12 IST, is_stale=false, 0 rejected. Both OGD and India API development synchronization disabled/not_run; this is correct for a retained snapshot transfer, not a live attempt. Disposable live acceptance and official cooldown remain separate. Narrow owner visual confirmation of new counts/freshness and Knowledge Hub may accompany final release checks; no other browser or automated rerun required absent changes. Repository baseline still main `776e68f`; exactly 357 changed/untracked paths match seven proposed groups, index empty, tracked diff whitespace check clean (CRLF conversion notices only). No commits, push or deployment performed; no GitHub workflow directory exists yet. Next: owner-approved scoped commits after source-rights exclusions and staged review, then CI/CD and private production preparation. Public artifact redistribution/hosting rights remain independent mandatory gates; preserve M06 historical-only restrictions.
