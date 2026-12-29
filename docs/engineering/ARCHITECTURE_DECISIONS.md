# Architecture decisions

This is the decision record for the implementation work. Decisions preserve the root [`roadmap.md`](../../roadmap.md) and its modular-monolith direction.

## ADR-001 — Keep core KrishiNect a modular monolith

**Status:** Accepted for current implementation.\
Keep FastAPI business domains in the existing application. Do not extract new microservices without demonstrated operational or scaling need. Keep ML inference behind its existing standalone HTTP boundary.

## ADR-002 — Preserve existing recommendation services

**Status:** Accepted; owner-reserved.\
Do not modify training, artifacts, datasets, notebooks, evaluation, or model behavior. Application work may inspect and test integration contracts only. Do not claim new models exist.

## ADR-003 — API startup must not perform schema/data deployment work

**Status:** Implemented in A2; live database verification pending.\
Alembic upgrades and demonstration seeding should become explicit operational commands. API startup should validate dependencies and serve requests without changing schema or populating sample market data.

## ADR-004 — Keep client-compatible safe error envelopes

**Status:** Implemented in A1; nine A1 regression checks pass using an immediate-await runner for mocked DB calls. A retained real-event-loop variant is skipped on managed Windows unless opted in; true database concurrency remains unverified because Windows event-loop socket-pair initialization stalls.\
Preserve the existing string `detail` field used by the frontend, add a stable `code`, and never serialize rejected request input or internal exception text.

## ADR-005 — No invented business data or market prices

**Status:** Accepted and implemented in A2.\
Development fixtures are opt-in and clearly identified. Production UI/API must provide empty/stale/unavailable states rather than present demonstration values as live market data.

## ADR-006 — Database changes are forward migrations

**Status:** Accepted; schema work pending A3.\
Do not rewrite migration history. Design schema changes first, create reversible forward migrations, and validate only against a disposable PostGIS database unless the owner explicitly approves another target.

## ADR-007 — Payments and external credentials remain owner-controlled

**Status:** Accepted.\
Do not integrate payments or provision external accounts. Provider interfaces and safe unavailable states may be prepared; credential acquisition and provider decisions remain manual actions.

## ADR-008 — Preserve enum schema and add invariant checks forward

**Status:** Implemented in migration revision 003; database application pending.\
ORM enum types now match the native PostgreSQL enum types created in revision 001. Listing price/quantity and mandi range checks are additive in revision 003. Existing migration history remains unchanged; invalid legacy rows cause the new migration to fail for review rather than being rewritten automatically.

## ADR-009 — WGS84 GeoJSON contract and measured parcel area

**Status:** Implemented in application code; PostGIS execution unverified pending the disposable test target. No schema migration was needed because `farm_locations.geometry` is already generic PostGIS geometry with SRID 4326 and a GiST index.
Accept only 2D Point, Polygon, and MultiPolygon GeoJSON in `[longitude, latitude]` order, validate topology with Shapely, and store as SRID 4326 without implicit reprojection. Derive polygon/multipolygon parcel area using PostGIS geography and report hectares. A point has no boundary area; preserve its optional manually entered value. Bound imports and spatial search results. Farm deletion remains the existing hard-delete behavior until retention/audit policy is decided. Farm crop cycles, soil, and activity history require a reviewed schema proposal and a separate forward migration.

## M03 platform integration — 28 December 2026 IST

M03 farmer-only bounded multipart gateway, qualified response validation, private field-linked classification/optional geotag history, GIS observation map, Grad-CAM, approved knowledge lookup and farmer navigation implemented without new schema or model changes. 21 new warning-strict backend boundary tests passed (8.70s); full backend security 132 passed, 2 existing managed-Windows async skips (11.12s). Actual hash-verified validation image direct and adapter HTTP ASGI responses matched exactly with and without Grad-CAM: Apple___Apple_scab, 0.795601487159729, 1.0.0-candidate, readiness 200; no held-out rerun. TypeScript no-emit passed; frontend tests/lint/build final results blocked by unsolicited telemetry auto-review, no bypass. 97 disposable DB tests collected, not executed (no credentials/safety gates); browser/network acceptance pending. See [M03_PLATFORM_INTEGRATION_ACCEPTANCE.md](M03_PLATFORM_INTEGRATION_ACCEPTANCE.md) for exact scope, owner commands and open checks. No M04–M06, unrelated platform, artifact, database, commit or push changes. R08 M03 implementation pending acceptance; R04/G3 and broader gates remain open. Preserve all six modules, F01–F27 and R00–R10. Next: guarded owner verification and browser D01–D07 before M03 signoff; keep subsequent ML integration separate.

Additional live socket evidence: agent-started Uvicorn PID 35172 on 127.0.0.1:8003 returned three readiness GET 200 and two adapter POST 200, confirmed in actual service logs (Grad-CAM off/on, exact Apple___Apple_scab, 0.795601487159729, 1.0.0-candidate); exited cleanly. This establishes standalone network/adapter parity, not authenticated gateway/browser acceptance. The final minor frontend stale knowledge-response guard was added after the successful TypeScript check; final frontend re-verification remains owner-side.
