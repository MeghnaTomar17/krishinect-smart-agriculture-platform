# Non-ML functional sprint — 28 December 2026

Scope: `task(8).txt`, non-ML changes only. Existing dirty working tree is not a new clean baseline. M06's parallel work, source qualification workspaces, code, datasets, model artifacts, holdout, and related release gates are explicitly outside this sprint. No application database was written by this sprint; no Git staging, commit, reset, stash, clean, or push.

## 1. Functional matrix

Status describes implementation, not release-gate acceptance. Prior verification is not a substitute for acceptance of the new changes.

| Feature | Status | Sprint result / remaining dependency |
|---|---|---|
| F01 identity/profiles/sessions | Existing | Preserve authenticated role isolation, account/profile/session workflows. SMTP and production account verification remain environment-dependent. |
| F02 farmer/buyer dashboards | Existing + improved | Saved-listing count now agrees with visible saved listings; existing authorized totals preserved. |
| F03 private farm/field GIS | Existing | Drawing, editing, import/export, PostGIS area and owner-scoped spatial endpoints preserved. |
| F04 field cycle/observation history | Existing | Existing owner-scoped persisted timeline preserved. |
| F05 crop recommendation | Preserved | M01 not changed. |
| F06 fertilizer recommendation | Preserved | M02 not changed. |
| F07 disease classification/Grad-CAM/geotags | Preserved + GIS enhancement | Optional map-only paginated browsing of all owner geotags, 100 records per request, independent of history page; no inference change. |
| F08 weather | Implemented; live retrieval blocked | Existing Open-Meteo field forecast, timezone, attribution, timestamps, deterministic notes and stale states; bounded retry and memory cache cap added. Live probe failed DNS resolution. |
| F09 mandi observations | Implemented; initial import pending | Official OGD export adapter, optional credentialed resource API, audited admin import, explicit unit and grade identity, source freshness and import counters. Need actual export/API access. |
| F10 nearby mandis | Existing; real locations pending | Verified-location-only PostGIS distance search preserved. Official export has no coordinates; an independently sourced market crosswalk is required for geographical coverage. |
| F11 listing marketplace | Existing | Create/edit/publish/lifecycle, quantity/unit, image, search and public locality preserved. |
| F12 spatial listing discovery | Existing | Rounded consented public coordinates, distance search and private-field separation preserved. |
| F13 messages/notifications | Existing | Participant filtering, chronological paging, persisted read states and notifications preserved. |
| F14 buyer inquiries | Existing | Create/respond/withdraw/close and inquiry messaging preserved. No reservation/payment implied. |
| F15 favorites/quality/multiple images (TARGET) | Partial | Existing persisted favorites improved with atomic idempotency, independent pagination and visible count. Multiple-image and structured quality/grade marketplace listing expansion not undertaken; observed mandi grade identity is separate. |
| F16 stock reservation/order (TARGET conditional) | Deferred | Owner business-policy approval required; inquiries are not reserved stock or orders. |
| F17 analytics/timeline | Existing + improved | Owner metrics preserved; favorites visibility semantics aligned. |
| F18 admin/governance | Implemented/extended | Existing moderation, audit, user control; audited approved-text add/update/remove, official CSV import, additive commodity taxonomy management. No category deletion or role escalation path added. |
| F19 cited knowledge | Implemented; corpus review pending | Existing PostgreSQL full-text search, bounded passages, crop filtering, source metadata, admin management. Five original sourced reference notes validated; not indexed until operator review. No real retrieval benchmark yet. |
| F20 generative RAG (TARGET conditional) | Deferred | Cited search is the delivered mode; no expensive or unqualified generative runtime introduced. |
| F21 responsive/a11y/security/deployment | Partial | Targeted forms, error/loading states and role controls; consolidated acceptance, final UI polish, deployment/security assessment remain. |
| F22 payments/escrow/KYC/logistics | R2 | Out of scope. |
| F23 verified reviews/disputes | R2 | Out of scope; no approved completed-order model. |
| F24 M04–M06 | Preserved / M06 parallel | No model work, M06 implementation changes or evaluation. |
| F25 localization/offline/PWA/SMS | R2 | Out of scope. |
| F26 satellite/NDVI/IoT/expert network | R2 | Out of scope. |
| F27 advanced finance/contracts/logistics | R2 | Out of scope. |

## 2. Work packages A–K

| Package | Implemented / preserved | Remaining |
|---|---|---|
| A weather | Bounded one retry on transient 502/503/504/transport failures, no retry on invalid/429; memory cache hard cap 2,048; existing field weather maintained. Explicit requested field is fetched by exact owned ID, never silently replaced; stale current conditions and timezone-specific observation/retrieval times labelled. | Provider plan/activation and actual internet access. |
| B mandi | Official CSV schema adapter; bounded optional OGD API paging; no inferred coordinates or units; grade preserved in series label; rejects conflicting keys, unknown crops and missing prices; source-scoped transaction lock; timestamps and rejection counts; admin import and add approved commodity. | Obtain real export, verify source unit/rights, import authorized DB. Resource API is conditional, market-coordinate crosswalk not supplied. |
| C knowledge | Existing cited search + chunk-size cap, transaction-scoped source locking, admin index/update/revoke with licence attestation and audit, crop filter and source context, five reference notes with review-only bundle command. | Owner source/content review and indexing, real retrieval evaluation. |
| D GIS | Existing boundaries, field ownership and spatial search; optional explicit Browse all saved geotags map pages (max 100, owner/field scoped, only valid numeric WGS84 geotags). | Real PostgreSQL and browser acceptance after concurrent M06 work. |
| E farmer marketplace | Existing workflow preserved; no payment/order expansion. | Consolidated acceptance; optional F15 structured quality/multiple images not delivered. |
| F buyer marketplace | Existing browsing/inquiries; saved-listing pagination and atomic save/remove, independent error and loading handling. | Consolidated acceptance. |
| G messaging/inquiries | Existing participant and inquiry architecture preserved; no new infrastructure. | Consolidated two-account workflow acceptance. |
| H admin | Existing moderation, operational counts; approved market CSV and knowledge mutations, additive category endpoint, audit events. | Real DB authorization/mutation acceptance, production admin onboarding. |
| I dashboards/integration | Visible favorites count aligned; existing navigation and data origins preserved; M06 availability not modified. | All-module final integration after M06. |
| J frontend | New functional admin tabs/forms, knowledge crop search, source status retry/freshness, enhanced map and favorites workflows. | Dedicated premium visual pass, accessibility/manual smoke. |
| K production | Existing schema, API container and dependencies reused. `MANDI_OGD_API_KEY` optional, secret-valued. No migrations or dependency additions. | Provider activation, actual DB integration, final production configuration and deployment. |

## 3. Sources and operator execution

### Weather

Open-Meteo forecast: https://open-meteo.com/ ; data attribution CC BY 4.0, hosted free endpoint restricted to non-commercial use under provider terms. Confirm appropriate usage plan before setting `WEATHER_PROVIDER=open_meteo` in the actual backend environment. Production default remains disabled. A direct public Delhi-coordinate probe (not the user's location or farm) failed with `httpx.ConnectError: [Errno 11001] getaddrinfo failed`; no weather data fetched or persisted.

### Market observations

Directorate of Marketing & Inspection / AGMARKNET official resource: https://data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi ; official catalog: https://data.gov.in/catalog/current-daily-price-various-commodities-various-markets-mandi ; resource endpoint description: https://data.gov.in/apis/9ef84268-d588-465a-a308-a864a43d0070 . Official resource describes daily observed price records and Government Open Data License - India. The API page currently says the API is unavailable/requestable; no real API key or downloaded official CSV was used. Do not claim a successful synchronized source until verified in the target environment.

Admin → Market Data supports operator-verified official CSV up to 500 KB. Explicitly confirm source and price unit (no inferred unit), then check the acceptance/rejection counts. Unrecognized commodities are rejected; reviewed additional category names/slugs can be added by an administrator. Bigger official exports (max 32 MB, 100,000 rows) use CLI, from `backend` with intended DB environment explicitly configured:

```powershell
& ..\.venv\Scripts\python.exe -m app.services.agmarknet_sync --file 'PATH_TO_OFFICIAL_EXPORT.csv' --unit quintal
```

`quintal` is illustrative: only specify the actual confirmed unit. If API access is restored and a credential authorized, set `MANDI_OGD_API_KEY` privately in backend environment and use `--api --state 'VERIFIED_STATE_NAME' --limit 5000 --unit quintal`. Never put key in command, logs or browser. The API adapter aborts on unavailable, truncated or oversized results; no source data is written by failed retrieval. Source failures preserve existing dated observations. The import hash is for normalized CSV; retain original export separately for raw-source traceability. Existing normalized `mandi_import` CLI supports sourced coordinates with explicit location provenance; no coordinate crosswalk is provided or inferred.

### Knowledge

`backend/knowledge/starter_corpus.json` contains five concise original factual reference notes (FAO soil/nutrient management, conservation agriculture, IPM; University of Minnesota Extension tomato early blight and potato late blight). Exact sources and applicability regions are in the manifest. These are authored notes referencing the linked sources, not reproduced extension publications or validated Indian treatment recommendations. No source publication date is invented. Review the notes and source links before approval; validation was performed without database writes.

```powershell
& ..\.venv\Scripts\python.exe -m app.services.knowledge_bundle --file knowledge/starter_corpus.json
# Only after review/permission and intended database confirmation:
& ..\.venv\Scripts\python.exe -m app.services.knowledge_bundle --file knowledge/starter_corpus.json --approve
```

Alternatively use Admin → Knowledge to index approved sources with audit and permission confirmation. The existing CLI remains available for trusted local operators. Actual database corpus counts and retrieval relevance remain to be verified; search is not generative RAG.

## 4. Changes and API boundaries

- Weather: `backend/app/services/weather_provider.py`, `weather_service.py`, `frontend/src/pages/weather/Weather.tsx` and test, exact-field fetch in `frontend/src/services/mapService.ts`.
- Market observations: `backend/app/services/agmarknet_sync.py`, `mandi_import.py`, `mandi_service.py`, `backend/app/schemas/mandi.py`, config/env example, `frontend/src/components/mandi/NearbyMarkets.tsx`, `frontend/src/types/mandi.ts`.
- Knowledge/admin: `backend/app/services/knowledge_service.py`, `knowledge_bundle.py`, `backend/knowledge/starter_corpus.json`, `backend/app/routers/admin.py`, `backend/app/schemas/admin.py`, `frontend/src/pages/admin/{Admin,KnowledgeManagement,MarketDataManagement}.tsx`, `frontend/src/pages/knowledge/Knowledge.tsx`, `frontend/src/services/adminService.ts`, `frontend/src/types/platform.ts`.
- GIS map-only: `backend/app/services/observation_map.py`, `backend/app/routers/maps.py`, `frontend/src/services/mapService.ts`, M03 page's observation-map view and test. No model inference or prediction storage change.
- Marketplace: `backend/app/services/inquiry_service.py`, `analytics_service.py`, `frontend/src/pages/inquiries/Inquiries.tsx` and test.
- Tests: `backend/security_tests/test_non_ml_completion.py`, `frontend/src/pages/admin/DataManagement.test.tsx`, disease and inquiry frontend regressions.

New endpoints (existing `/api/v1` prefix):

- `GET /admin/knowledge`, `POST /admin/knowledge`, `POST /admin/knowledge/{document_id}/remove` — admin-only list, upsert, revoke.
- `POST /admin/market-data/import`, `POST /admin/categories` — admin-only audited official-export import and additive taxonomy.
- `GET /maps/disease-observations` — farmer-only geotagged M03 records, optional owned field and bounded pagination.
- Existing `/mandi/sources` additionally reports last successful import separately from last completed import.

No new services, migrations or dependencies. No public deployment, model execution, source-dataset manipulation or M06 acceptance.

## 5. Verification and remaining acceptance

Executed from `backend`:

```powershell
& ..\.venv\Scripts\python.exe -m pytest security_tests/test_non_ml_completion.py security_tests/test_weather_contracts.py security_tests/test_platform_stabilization.py -q
& ..\.venv\Scripts\python.exe -m alembic heads
& ..\.venv\Scripts\python.exe -m app.services.knowledge_bundle --file knowledge/starter_corpus.json
```

Backend targeted suite: **27 passed**; latest run 9.24 s. Includes role rejection and permission checks against the actual ASGI routes, mocked source transport, strict source/grade parsing, weather retries/cache, bounded owner map query. One migration head, `011_governance_knowledge`; no migration applied. Five reference records validated; not indexed. No real provider success, database integration of the newly added mutations, or retrieval benchmark is asserted. Existing owner 99/99 integration and earlier frontend checkpoint predate these edits and must not be treated as their verification.

Unexecuted this sprint: disposable PostgreSQL integration for new writes and map filtering, full platform regression, browser acceptance, production build/runtime deployment, provider-backed weather and observed market ingestion. No reason to rerun the complete prior database suite while M06 is still active; consolidate afterward using the unchanged safety guards. Frontend targeted status and Git checkpoint recorded below.

Executed from `frontend`:

```powershell
node node_modules/vitest/vitest.mjs run src/pages/admin/DataManagement.test.tsx src/pages/recommendation/DiseaseDetection.test.tsx src/pages/mandi/MandiPrices.test.tsx src/pages/inquiries/Inquiries.test.tsx src/pages/weather/Weather.test.tsx
node node_modules/typescript/bin/tsc --noEmit -p tsconfig.json
node node_modules/eslint/bin/eslint.js src/pages/admin/KnowledgeManagement.tsx src/pages/admin/MarketDataManagement.tsx src/pages/admin/DataManagement.test.tsx src/pages/admin/Admin.tsx src/pages/knowledge/Knowledge.tsx src/pages/recommendation/DiseaseDetection.tsx src/pages/recommendation/DiseaseDetection.test.tsx src/pages/inquiries/Inquiries.tsx src/pages/inquiries/Inquiries.test.tsx src/pages/weather/Weather.tsx src/pages/weather/Weather.test.tsx src/components/mandi/NearbyMarkets.tsx src/services/adminService.ts src/services/mapService.ts --max-warnings 0
```

Frontend targeted suite: **28/28 passed, 5/5 files, 8.72 s**. TypeScript and scoped zero-warning ESLint both exited 0. Earlier test fixture assertions (mock SQL formatting and JSDOM file-input submission constraints) failed before correction; final targeted runs above supersede them. Actual browser file selection/import must still be validated during consolidated acceptance.

## 6. Git and release status

Final observed branch `main`, HEAD `776e68f`, 75 modified tracked paths and 86 untracked entries (includes the large pre-existing and concurrent M06 working tree; not a count of sprint-only changes). Index empty, `git diff --check` exited 0. No staging, commit, push, deletion of acceptance records, or other Git state mutation. No G2/G3/G4/G5 or R04 acceptance claimed.

Next: owner confirms provider terms and official source unit/rights, obtains actual OGD CSV and verified market location data, reviews reference notes and indexes corpus into the intended database. Finish M06 independently. Run consolidated disposable DB and frontend regression, browser workflows and final UX/security/deployment checks before public startup.
