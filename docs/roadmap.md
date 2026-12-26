# KrishiNect implementation status

The root [roadmap.md](../roadmap.md) is the authoritative engineering roadmap and phase definition. This file is a current status snapshot, not a competing phase plan.

**Snapshot date:** 2026-12-13
**Project maturity:** early MVP; not production-ready.

## Current implementation

| Capability | Current status | Evidence / limits |
|---|---|---|
| Farmer/buyer authentication and profiles | Implemented, externally gated for delivery/production | Phase 03 adds verified registration, short-lived access JWTs, rotating hashed refresh tokens, persistent sessions/revocation, recovery/password change, PostgreSQL-backed rate limits, and memory-only frontend access-token state. SMTP and HTTPS production deployment remain unverified. See `engineering/AUTHENTICATION_ARCHITECTURE.md`. |
| Listings and marketplace | Partial / in progress | Farmer draft/publish/edit and buyer browse/detail/contact include search, category, state/district, price/quantity ranges, sorting and pagination. Current-state transitions are enforced; hard deletion is blocked pending soft-delete policy. Image orphan cleanup, database-backed verification, and rendered review remain. Orders, favorites, quality fields, and transaction flows are deferred. See `engineering/MARKETPLACE_GAP_ANALYSIS.md`. |
| Mandi intelligence | Partial | Filters, history and dashboard queries exist; source provenance/live feed is absent. Demo data is opt-in development-only. |
| Farm GIS | Partial / in progress | Owner-scoped Point/Polygon/MultiPolygon contracts, bounded paging/import/spatial routes, PostGIS boundary-area calculation, and Leaflet boundary editing/GeoJSON are implemented. PostGIS API verification and rendered map QA remain blocked; farm crop/soil/activity history is not modeled. |
| Messaging/notifications | Partial | Cursor history, ordered thread summaries, unread counts, read-status synchronization, and visible-tab HTTP polling; recipient-scoped paginated notifications, unread counts and mark-all-read. Browser workflow and database integration remain to verify. Retention and external channels remain undecided. |
| Farmer/buyer dashboards | Implemented against existing API data | Farmer listing/farm/market/activity summaries and buyer marketplace/mandi/message/notification panels use existing persisted APIs, with partial-failure retry. Buyer listing metric uses server total. Transaction-dependent metrics are explicitly unavailable. Browser-rendered review is blocked by local socket restrictions. |
| Analytics | Partial / in progress | Farmer listing activity, current status, available quantity by unit, farm area, and real mandi price summaries are exposed and rendered. Order/sales metrics remain unavailable without an order workflow; buyer summary is mandi-only. |
| Crop Recommendation | Implemented, deployment unverified | Existing service, adapter, API and UI are present. Model development remains owner-reserved. |
| Fertilizer Recommendation | Implemented, deployment unverified | Existing service, adapter, API and UI are present. Model development remains owner-reserved. |
| Weather | Partial / provider gated | Non-ML weather contracts, opt-in provider adapter, bounded process cache, owned-farm route, and farmer UI exist. Provider defaults disabled pending owner licensing/configuration; rendered review remains open. |
| Yield/price/pest/disease, irrigation, assistant/RAG, admin | Missing or placeholder | No complete application workflow or model implementation; new ML development is owner-reserved. Admin routes remain unexposed. |
| Deployment/operations | Partial | Local Dockerfiles and Compose exist; CI, monitoring, backup/restore and production validation are missing. |

## Engineering execution

Current milestone evidence and next dependencies are maintained in [engineering/IMPLEMENTATION_LOG.md](engineering/IMPLEMENTATION_LOG.md). The repository audit is [engineering/REPOSITORY_AUDIT.md](engineering/REPOSITORY_AUDIT.md). Production readiness is tracked in [engineering/PRODUCTION_READINESS.md](engineering/PRODUCTION_READINESS.md).

- A1 secure API errors/configuration: implemented with persistent auth lifecycle, generic account responses, JWT claim enforcement, transactional refresh rotation/replay handling, shared database rate limits, and secure browser token transport. Phase 03 backend security/integration and frontend tests pass; 2 existing Windows socket-pair tests remain skipped. SMTP and production proxy/cookie behavior are not verified. See the Phase 03 section in `engineering/IMPLEMENTATION_LOG.md`.
- A2 startup/migration safety: partially complete; API startup no longer migrates or seeds. Database execution is pending a disposable PostGIS target.
- A3 database integrity: partially complete; native enum alignment and core listing/mandi checks have an additive revision. Live migration validation is pending a disposable PostGIS target.
- D upload security: implemented, verification partial; six synchronous upload checks pass, including MIME spoof, metadata removal, bounded in-memory reads, atomic writes and failure cleanup. Real event-loop/disk-spooled upload verification remains open. Public static storage, cleanup, and retention policy remain open.
- E messaging: keyset-paginated message history and batched thread summaries are implemented; message-received notifications use an owner-scoped API/UI and batched reference validation. Unit tests pass; database integration is pending a disposable PostGIS target.
- L frontend: design tokens, responsive authenticated shell, login/register screens, shared primitives, and data-backed farmer/buyer dashboards are in place. Frontend lint, component/service/guard tests, TypeScript and production build are now configured. Marketplace work is in progress. The local Vite server reports ready on loopback, but Windows denies local socket access and the isolated browser times out; rendered and accessibility review remain unverified.
- H weather and analytics: initial non-ML provider and analytics slice implemented without schema changes. Open-Meteo remains opt-in and must not be enabled for commercial use without an appropriate license/plan. Analytics derives only from listing, farm, and mandi records; sales/order totals remain unavailable. Rendered review and axe audit remain open.
- Phase 04 interim (2026-12-13): dashboard/listing/messaging/notification slices now include the work recorded in the Phase 04 continuation of `engineering/IMPLEMENTATION_LOG.md`. Backend integration discovery is **56**, but this continuation could not run DB tests because the current process lacks a valid isolated disposable URL and safety-gate environment. Backend security checks passed 73 with 2 documented Windows skips; frontend verification passed 34 tests, lint and build. Vite reports ready, but both local PowerShell HTTP and Edge timed out on loopback, so no rendered review or browser E2E is claimed. No schema migration or ML change was made.

Do not claim production readiness from source presence or documentation alone. See [MANUAL_ACTIONS.md](../MANUAL_ACTIONS.md) for owner decisions and external prerequisites.
