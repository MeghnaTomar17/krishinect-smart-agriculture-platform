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
