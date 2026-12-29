# KrishiNect — final comprehensive project audit

**28 December 2026 IST. Read-only release assessment, not release approval.** This report and its three FINAL_* companions supersede fragmented task tracking without deleting prior evidence. Owner's task(10).txt explicitly revises initial M06 scope to historical intelligence and completed forecasting research; do not revive V3 or weaken qualification. Public historical data use remains subject to source rights.

## 1. Repository and evidence baseline

`main` HEAD `776e68f` (62d2021 security, 18651d5 stabilization, 776e68f engineering evidence). Initial index empty; 85 modified tracked paths, 105 untracked status entries (directories collapsed). Includes extensive parallel ML, weather, mandi, knowledge, GIS and frontend work. Not a clean release revision. Preserve existing source, notebooks, data and all original artifacts. Exclude `workspacem06-v2.1-preflight-pytest-*` and other runtime files from staging; do not delete them. No remote fetch or Git writes.

Evidence: actual `backend/app/main.py`, routers, models, schemas, services, config/dependencies, frontend route declarations/layouts, ML cards and qualification reports, infrastructure files, migration inventory; master F01–F27/R00–R10, EXECUTION_PLAN, DEVELOPMENT_HANDOFF, IMPLEMENTATION_LOG, POST_CLAUDE_INTEGRATION_AUDIT, OVERNIGHT_EXECUTION_REPORT, M01_M05_BROWSER_ACCEPTANCE, R04 handoffs, NON_ML_FUNCTIONAL_COMPLETION_SPRINT, MANDI_INTELLIGENCE_CLOSURE, AGRICULTURAL_KNOWLEDGE_GOVERNANCE_CLOSURE, PREMIUM_FRONTEND_PRODUCT_AUDIT, Living Terrain design/acceptance documents and supplied owner results. Static inventory and existing evidence, not exhaustive line-by-line security proof. No DB/provider/browser access, tests, training, migrations or imports; no secrets inspected. Status COMPLETE applies to verified bounded scope, not production approval; IMPLEMENTED means final verification pending. Other statuses: PARTIAL, CONFIGURATION REQUIRED, DATA REQUIRED, BLOCKED, NOT STARTED, DEFERRED, NOT APPLICABLE, UNKNOWN.

## 2. Component assessment

| Component | Primary status | Integration / operational state | Verification evidence / remaining |
|---|---|---|---|
| Core auth/session | COMPLETE (R01 baseline) | API/UI connected, prior real login/reload/logout | G1 historical; current consolidated regression pending |
| Public registration/SMTP/recovery | CONFIGURATION REQUIRED | routes/forms and STARTTLS adapter present | actual fresh mailbox verification, login, reset unconfirmed |
| Roles/dashboards/profile | IMPLEMENTED | real owner totals, redesigned shell | older smoke; later layout not browser verified |
| GIS, field records | IMPLEMENTED | PostGIS ownership, revisions, map history | owner create/history and corrected marker flows verified; release regression only |
| M01/M02 | COMPLETE | qualified benchmark models, integrated | actual prior reference predictions; current scoped regression + rights |
| M03 | COMPLETE (bounded prior acceptance) | qualified CNN, Grad-CAM/history and disease GIS | owner confirmed marker placement, popup, refresh persistence, fitting and field filtering; release regression only |
| M04 | COMPLETE (bounded historical model) | actual standalone parity and browser reference | source rights and current contract acceptance |
| M05 | COMPLETE (bounded persistence) | deterministic standalone and UI | no trained model or irrigation claims; rights/acceptance |
| M06 research | COMPLETE | final evaluation done, no qualified horizons | no further training or evaluation |
| M06 history | IMPLEMENTED | historical artifact/gateway/UI, private research flag | artifact-backed in-process pass; public use rights and browser pending |
| Weather | CONFIGURATION REQUIRED | Open-Meteo implementation, default disabled | direct connectivity owner reported, live authenticated UI pending |
| Operational mandi | IMPLEMENTED | official owner import | readback and browser pending at current scope |
| Nearby mandi | IMPLEMENTED AND OWNER BROWSER VERIFIED | limited pilot coverage; no nationwide claims | Owner verified 100 km radius: Beri APMC 75.8 km, Gohana APMC 82.3 km, market-specific prices, dates and point provenance. Exact DB reconciliation and release regression pending. |
| Marketplace/inquiries/favorites/messaging | IMPLEMENTED | public discovery, owner lifecycle, two-account workflows | prior smoke, later changes require consolidated acceptance |
| Admin/analytics | IMPLEMENTED | audit, moderation, source governance, unit-safe metrics | current role/data acceptance |
| Knowledge | COMPLETE (prior publication/browser) | published resources visible in authenticated farmer workspace; 15 expected manifest records | exact current count/digests pending read-only confirmation; retrieval regression only |
| Living Terrain | PARTIAL | actual new landing, brand, shell, map, styles | latest rendered, responsive/accessibility and test gates pending |
| Deployment | PARTIAL | local scaffold Compose and three Dockerfiles | production topology/security/backup/TLS absent or unverified |

Production readiness: not established for any component. Functionality largely implemented; configuration, data confirmation, visual completion, release verification and packaging remain distinct milestones. No arbitrary percentages.

## 3. ML scientific and API audit

All six service directories contain actual implementation; `ai-assistant`, `shared`, `weather-intelligence` scaffold directories do not count as extra inference services. Weather is backend provider/rules; Knowledge is cited PostgreSQL full-text search, not generative RAG. Use exact existing export manifests, never raw datasets at runtime. No new hash or inference computation here.

| Module | Source, frozen selection and metrics | API, verification, scope |
|---|---|---|
| M01 | 2,200 structured balanced examples, 22 crops, seven N/P/K, temperature, humidity, pH, rainfall inputs; ExtraTreesClassifier held-out macro F1 .996966. Packaged joblib (17,686,745 bytes), metadata, SHA manifest. | `/health`, `/health/ready`, `/predict`; three ranked recommendations, version, uncalibrated model score. Farmer-only gateway, field history. Prior 13 tests, Rice 69.7% model score rendered. Not validated real farm suitability. `crop-recommendation/README.md`, research and src. |
| M02 | 4,513 rows, five Western Maharashtra districts, seven soil colors, 16 crops, 19 categories; 3,610/903 stratified seed42; one-hot pipeline + Extra Trees, original features, accuracy .954596, macro F1 .971207. Dataset version discrepancy documented. | Nine typed inputs, category validation, prior 7 tests and rendered 19:19:19 NPK 55.3% score. No dosage or calibrated success probability. `fertilizer-recommendation/MODEL_CARD.md`. |
| M03 | PlantVillage pinned color snapshot, 52,448 eligible images, 38 classes, 36,715/7,873/7,860 group-aware split. 427,174 parameter custom CNN, 128x128 RGB, epoch18 of 20 validation winner; limited MobileNet comparison. Held-out accuracy .985369, macro F1 .981144 from saved predictions. | Five export checksums, eager/TorchScript parity, 75-file backup equality prior verified; CPU inference, image limits, Grad-CAM attention not lesion localization, farmer history and explicit geotags. Owner reference/heatmap/save and corrected GIS placement, popup, persistence, multiple marker fit and field filter succeeded. Controlled images not field diagnosis. CC BY-SA attribution and deployment review. `reports/M03_MODEL_CARD.md`, `M03_INFERENCE_CONTRACT.md`. |
| M04 | DES/India Data Portal via India Geodata; 1997–2022/23 historical crop/district/season, frozen validation-only Random Forest; held-out n16,762, R² .949391, MAE .606526 t/ha, RMSE 1.938652; 7,500 supported combinations. | Python 3.13.17 exact serialization deps; 12/12 stored parity, 9 tests, actual 3 GET 200, 12 POST 200, 7 invalid 422. Farmer gateway/support selectors/history. Historical regional estimate only, no publication vintages, future year or farm-specific promise. `yield-prediction/reports/MODEL_CARD.md`, `ATTRIBUTION_AND_LICENSE.md`; ODC-By attribution and unresolved catalogue/terms, owner private decision not public rights clearance. |
| M05 | 15 Zenodo 22115379 files, CC BY 4.0, 286,062 sensor observations, one Berambadi/Bechanahalli site at 50cm; 1118/651/537 splits. Residual v2 shallow RF failed 5/6 gates; persistence frozen. Held-out MAE .381485 pp, RMSE .733627 pp, R² .952085, bias −.005833 pp. | Next-day VWC% = origin measured daily mean (>=72 valid 15-min observations, IST). 537 identities, 12 exact refs, 68 passing tests, 28 real HTTP checks. No fitted params, dosage, threshold, farm generalization or interval. `irrigation-engine/reports/standalone_qualification.json`, model card and inference contract. |
| M06 | 20,829,034 mirror rows audited. 250 frozen series, original Kaggle v134/HF 2025 30,945 each, 30,941 exact + 4 permitted directional bound-to-null, no unexplained/modal discrepancies. National parity false. V2.1 72/72 fits, 18 artifacts, 216 refs, 161 run payloads. Last observed wins all horizons. | Source qualification Q1/Q2/Q3 PASS; 2025 one-shot complete; 0/3 forecast horizons qualified. 8 final hashes and 11,261 saved identities independently verified previous checkpoint. No retraining/re-scoring. Local ignored 210-file archive 126,954,180 bytes. `price-forecasting/reports/M06_V21_FINAL_QUALIFICATION.md` authoritative. |

M06 held-out (INR/quintal; target weekly median of daily modal prices, >=3 reporting days, one-week reporting lag):

| Horizon | n | MAE | RMSE | MASE | Bias | Qualified |
|---|---:|---:|---:|---:|---:|---|
| 7d | 3967 | 60.502836 | 105.036506 | 1.417617 | 7.044555 | No |
| 14d | 3788 | 74.366288 | 125.447526 | 1.791212 | 13.116156 | No |
| 28d | 3506 | 95.614732 | 157.519190 | 2.425233 | 23.817099 | No |

All failed MASE <=1 frozen threshold; positives and benchmark MAE/RMSE gates passed. No snapshot, no interval, no publishable forecast. Historical serving artifact 379,227 bytes, 50 Maharashtra wheat series / 6,563 observations through 2024-12-29 (not 250-series live product). `M06_PRIVATE_RESEARCH=true` only for permitted private usage; prior actual-artifact in-process liveness 200, metadata/support/history 200, forecast readiness/predict 503, invalid horizon 422. Do **not** make intentional forecast readiness failure block core startup. Public/commercial rights and direct government-record parity unresolved; obtain permission or owner approval for explicit history-disabled public mode, never enable private flag just to pass readiness. Operational mandi separate. Original G3 all-six-qualified-model wording cannot literally pass; explicitly record revised historical release scope, not a six trained-model claim.

## 4. API and backend inventory

Source-derived unique method/path operations in registered routers: **122 versioned + 2 health = 124**; excludes framework docs, implicit HEAD/OPTIONS, static uploads, standalone ML routes. Same path with distinct methods counts separately. Prefix `/api/v1` unless stated; actual route registration code in `main.py`. No dynamic OpenAPI run in this audit.

| Router count | Actual route groups / operations | Role boundary |
|---|---|---|
| auth 13 | POST farmer/buyer registration, login/refresh/logout/logout-all, password change/forgot/reset, email verification request/confirm; GET sessions, DELETE session id | throttled public entry, session/CSRF as appropriate |
| users 1; farmers 3; buyers 2 | GET me; farmer/buyer GET/PUT profile; farmer stats | current user/role |
| crops 10 | GET categories/listings/mine/analytics/id; POST listings/upload image; PUT id; PATCH status; DELETE id | public curated discovery, farmer owner writes |
| fields 13 | farms and fields each GET/POST root, GET/PATCH id, POST archive/restore; field revisions GET | farmer/owner |
| field_history 11 | crop-cycles list/create/detail/patch, soil observations list/create/void, activities list/create/void, timeline | owner |
| maps 10 | disease-observations; farms page/intersecting/nearby/root/detail; POST import/create; PUT/DELETE id | owner geo |
| predictions 2 | GET list/detail | farmer owner |
| recommendations 1; fertilizer 1; disease 1 | POST respective prediction roots | farmer + rate limits |
| regional 3 | GET yield support, POST yield and moisture | farmer + limits |
| price-forecasting 4 | GET metadata/support/history, POST forecast | farmer; unavailable 503 |
| weather 3; mandi 6 | GET current/forecast/farm; GET prices/filters/history/dashboard/markets/nearby/sources | field ownership / attributed observed price |
| inquiries 9 | POST create/respond/withdraw/close, GET list/detail; favorites GET, PUT/DELETE id | participant / buyer ownership |
| messages 4; notifications 4 | POST message, GET threads/with id, PATCH read; GET notification list/unread-count, PATCH read-all/id | participant |
| analytics 2 | GET farmer/buyer | role |
| admin 19 | GET overview/users/listings/reports/audit/knowledge; POST suspend/reactivate/hide/restore/resolve/knowledge/remove/import/categories; POST reports; GET knowledge search/resources/detail | admin writes, authenticated report/knowledge |
| health 2 | GET `/health`, `/ready` | liveness and DB SELECT 1, not all dependencies |

18 model, 23 schema and 29 service Python files; domain and adapter separation actual. `rate_limits.py` helper no route. Auth `core/dependencies.py` active user/role/expiry/revocation, optional bearer rejects invalid supplied tokens. `main.py` explicit CORS, generic errors, no startup migrations/seed, defensive headers, public static marketplace uploads. No required payments/orders/generative routes. Full contract and authorization verification deferred to consolidated acceptance.

## 5. Auth, GIS, data, commerce and governance

**Auth**: refresh HttpOnly/SameSite Lax, Secure `__Host-` cookie in production, CSRF cookie/header, rotation/replay revocation. Frontend memory-only access token, single-flight shared refresh and generation guard (former StrictMode race fixed). 202 Accepted registration/recovery/resend does not prove mail delivery: background SMTP failure safely logged; provider disabled returns 503. `auth.py`, `auth_service.py`, `email_delivery.py`, `frontend/src/services/api.ts`. Use one origin (localhost or 127.0.0.1, not mixed), production HTTPS/same-origin proxy. Fresh mailbox, verify, reset, expiry, logout-all/revocation/role acceptance pending. No credential/config values inspected or verification bypass.

**DB/GIS**: 13 sequential Alembic migrations 001_initial to 013_knowledge_catalogue; 012 taxonomy and 013 category/verified-date additive. PG18.4/PostGIS3.6.2 earlier 99/99 twice verified; latest supplied disposable identity read-only check confirms 013, not production. Development latest verified 012; 013 there unknown. Geography area, ownership, revision-aware update, archive/restore, spatial filters, GeoJSON import/export and append/void field history. `fields.py`, `field_service.py`, `gis_service.py`, `field_access.py`, `field_history_service.py`, `timeline_service.py`. `observation_map.py`, `/maps/disease-observations`, `DiseaseDetection.tsx`, `FarmMap.tsx`: explicit coordinates, lon/lat backend to lat/lon Leaflet, bounded owner/field pages, marker popups and fit bounds, no fabricated location. Prior map opened but marker absent; owner now confirms corrected marker placement inside field, popup, refresh persistence, multiple-marker fitting and field filtering. Retain release regression only. Verify attribution, privacy, mobile editing and stale revision rejection. No schema or record mutations here.

**Weather**: `weather_provider.py`, `weather_service.py`, `Weather.tsx` Open-Meteo exact owned field, current/forecast with observation/retrieval timestamps and timezone, bounded retry/cache 2,048 entries and stale TTL. Default `WEATHER_PROVIDER=disabled`; direct connectivity owner reported, not authenticated app acceptance. Approve provider plan/terms and enable/configure only intended environment; stale / unavailable must remain honest.

**Mandi**: `agmarknet_sync.py`, `mandi_import.py`, `mandi_service.py`, 012, `MandiPrices.tsx`, `NearbyMarkets.tsx`: official source, explicit quintal unit, exact series/variety/grade provenance, unverified legacy exclusion, transaction lock, conflict rejection, taxonomy `mandi_only`, idempotency, freshness. Owner run 3d0eb933-e308-4520-bae3-213f9f0aecbb with e0735cecdd8b631d5f13237a98c4abbda017c09e175ba980fa938746cbeaef4d: 14,064 inserted, 2,136 unchanged, 0 updates/rejects, 265 added, latest 2026-12-28. Expected 16,200 source observations and 271 categories; actual DB count not independently proven. Task source inventory 1,732 markets/27 states-UTs; closure measured 1,722 distinct names, not comparable to composite identities. Later run 133ce4c8-589b-4ced-b6b8-ae549f20b26f (b05d6f60e0e8013f6d9152327c8353c9a1811651cdceb68a97f2706fec8dcf4c) reported all 16,200 unchanged. Latest owner disposable output confirms 013 and pass1 16,200 inserted, 265 added, 0 reject; subsequent output truncated. Do not combine DBs or assume completion. Pilot crosswalk offline matched Beri APMC 1, Gohana APMC 17, Mumbai-Onion & Potato Market 2 rows = three sourced keys/20 rows. Persisted point readback unknown. Nearby PostGIS straight-line from verified locations only, no fabricated centroids. Reconcile actual coverage, audit/import idempotency, source dates and taxonomy isolation from ML, listings and fields. `scripts/verify_mandi_knowledge_disposable.ps1` is guarded but mutates; do not blindly rerun a successful import. Manual imports sufficient; nationwide coordinates and scheduled ingestion deferred.

**Commerce**: crop service owner lifecycle/create/edit/archive/public curated browse and images; unit-safe filters/analytics, consented coarse public point; favorites pagination/atomic save, participant inquiries/respond/withdraw/close, conversation cursor tie-breaker, notifications/read state, moderation. Prior owner smoke verified listings/messaging; late changes require final scoped E2E. No stock reservations, payments, multi-image/structured grading mandatory requirement. Favorites delivered; other F15 target enhancements deferred.

**Knowledge/admin**: `knowledge_service.py`, `knowledge_bundle.py`, `backend/knowledge/starter_corpus.json`, 013, `KnowledgeManagement.tsx`, `Admin.tsx`: 15 local source candidates supersede five notes: 8 guidance, 7 national schemes, dated 2026-12-28 with publisher, licence, scope, URL, verification date. FAO/global and Minnesota references labeled, official scheme links; AIF/PMKSY windows not confirmed. Approved text + reason, stable-key idempotent chunks, GIN lexical rank, bounded cited excerpts, category/crop search, browse/detail/admin revoke/audit. No semantic RAG or eligibility engine. Owner confirms resources already published and visible to authenticated farmer. Exact 15-key/digest live readback remains pending; do not re-index or import again. Exclude all synthetic QA resources/accounts from production. Admin role not self-registration, trusted admin_cli onboarding. Current release retrieval/admin regression scheduled for Batch C.

## 6. Frontend coverage and design

`AppRoutes.tsx`: 34 path declarations incl catch-all, 33 concrete route patterns; authenticated feature lazy routes, shared loading and role guard. Current visual/mobile/manual acceptance pending across all; prior mocked tests and smoke do not establish latest rendering.

| Routes | Role / actual backend connection | Evidence/state |
|---|---|---|
| `/` | public landing, signed-in role redirect | new brand/landing, auth loading; new test not executed |
| `/login`, `/register`, `/forgot-password`, `/reset-password`, `/check-email`, `/verify-email` | auth API | form feedback; prior login/reload only; email unknown |
| `/farmer`, `/buyer` | role dashboards | live totals/saved data; opt-in saved geometry map; prior smoke, new shell pending |
| `/marketplace`, `/marketplace/:id` | public + authed | filters/details/loading/empty; prior discovery |
| `/marketplace/mine`, `/marketplace/create`, `/marketplace/:id/edit` | farmer | owner lifecycle, validated uploads, forms; older evidence |
| `/inquiries` | farmer/buyer | favorites/inquiries/messages, independent loading/errors |
| `/maps`, `/farms`, `/fields/:fieldId` | farmer | geometry/table/field history, revisions; corrected marker manually verified; release regression |
| `/crop-recommendation`, `/fertilizer-recommendation` | farmer | input/results/scores/history; prior real refs, contrast/rail retest |
| `/disease-detection` | farmer | upload/Grad-CAM/geotag/save status; real result and corrected marker previously verified |
| `/yield-prediction`, `/irrigation-intelligence` | farmer | constrained selectors/input/history/unavailable; owner refs prior |
| `/price-forecasting` | farmer | series selector/history chart/table/cutoff, unavailable notice, hidden forecast control unless qualified; rights/live browser pending |
| `/weather` | farmer | exact field/timestamp/current/stale/error; live provider pending |
| `/mandi` | authenticated | Official ingestion and expanded taxonomy complete; owner browser verified operational commodity, geography, prices, dates, units, pagination visible and nearby pilot. Filter/pagination behavior and nearby search release regression remain. |
| `/analytics` | farmer/buyer | owner totals/unit-safe; latest real counts pending |
| `/admin` | admin | users/moderation/audit, market/knowledge forms; mocked evidence |
| `/knowledge`, `/knowledge/:sourceKey` | authenticated | cited categories/detail/insufficient evidence; published catalogue owner verified; release regression |
| `/profile` | authenticated | profile and account security/session controls |
| `/messages`, `/notifications` | authenticated | persisted participants/read state; prior smoke |
| `*` | all | not found / role return link |

Living Terrain **already started** despite proposal-only report: `living-terrain.css`, `TerrainBrand.tsx`, `Landing.tsx`, auth/dashboard layouts, `FieldOverviewMap.tsx`, historical M06 composition, `public/living-terrain-hero.jpg` present. Generated original illustration is not actual farm; concept boards not rendered acceptance. System typography fallback; no unverified font licence. Prior approval recorded; do not restart. Shared styling not proof of deep distinct layouts for every route. Latest build previously reported 210 modules/3.37s/main 298.80 KB gzip 93.56 KB; latest lint/test/browser not established after managed telemetry rejection. Need real role route/visual review, heading contrast M01/M02, independent sidebar scroll, mobile layout, keyboard focus, reduced motion, chart alternatives, map usability, loading/empty/error. No screenshots or current test claims here.

## 7. Security/production findings

| Severity / register ID | Evidence / impact | Required action |
|---|---|---|
| P0 A01 | SMTP default disabled, actual signup/recovery mail unconfirmed | approved SMTP secrets, same-origin HTTPS, real mailbox lifecycle |
| P0 A06 | Existing rights caveats unresolved for unrestricted public use | Essential checks of existing evidence only; preserve notices, restrict affected artifact distribution/hosting and require explicit bounded release scope. No extended research. |
| P0 D01 | Local Compose only DB/backend/M02/frontend; dev defaults/exposed DB; other ML URLs loopback; frontend default nginx lacks proxy/SPA fallback | production internal network, all service builds, trusted runtime payload, same-origin TLS proxy; no public ML/DB ports |
| P0 D02 | no current image/dependency scans, restore, TLS/DNS, monitoring, proxy trust, retention acceptance | production hardening, scan and triage actual findings, backup/restore and rollback, privacy, release approval |
| P1 C01/C02 | security controls exist, post-change full tests unverified | final warning-strict suites and real role/account/geometry/upload tests; review trusted proxy rate limit and multi-tab session semantics |
| P1 B01/C02 | corrected M03 markers owner verified; current visual route completion pending | consolidate regression with approved visual scope |
| P2 D03 | stale docs/placeholder folders and research claims | update final README/API/architecture/deployment/portfolio with true evidence |

No invented exploitable vulnerabilities. Core password hashing, session revocation, role gates, structured SQL, validated uploads/re-encoding and limits, no-store auth, CORS/CSRF, generic errors have prior evidence. Static uploads intended public listing images; verify no private disease uploads exposed. Production config rejects local/default DB, insecure auth cookies, local CORS, non-HTTPS frontend, memory email; disabled email still permitted, so startup readiness must explicitly verify signup delivery. Backend CSP not frontend CSP. Public-use map/weather/data rights and privacy/retention must be reviewed before deployment; no current checks executed. Backend 3.11 image is not automatically compatible with M04 exact serialization 3.13; provision isolated service images/artifacts. No resource benchmark yet; measure CPU/RAM for concurrent six services, M03 Torch runtime and M04 RAM before sizing. No Converra infrastructure assumption.

## 8. Verification inventory and metrics

| Checkpoint | Recorded execution | Applicability |
|---|---|---|
| R01 | 106 security +59 integration twice +45 frontend +13 M01 +7 M02 =230 distinct; 12 prior smoke; B01–B09 owner | historical, not current whole tree |
| Post-Claude |113 security,95 DB twice,60 frontend, type/lint/build | prior committed baseline |
| Integrated M01–05 |161 security pass/2 explicit skips;99 DB twice 161.24/171.43s;72 frontend/20 files, type/lint/build pass; main 285.14 KB | owner current-at-time results; later backend/visual changes affect applicability |
| M03–M05 | actual five references owner; M04 9, M05 68, artifact parity and live checks per model cards | frozen scientific evidence remains |
| M06 | 29 input hashes, 23 preflight, 72 fits, 161 run payloads, 8 final; 8 rolling-std regression passes; earlier service/gateway/UI 20/23/4 | overlapping checkpoints not additive; no new fitting or evaluation |
| Non-ML catalogue | Mandi/GIS 19, AGMARKNET 8 targeted; 208 security pass/2 skips; frontend 111/30 files, lint/build pass | preceding latest Living Terrain, later DB scope pending |
| Living Terrain | build previously reported pass | latest full tests/lint/browser unconfirmed, no reviewer bypass |

Static test inventory: backend 23 security files/112 function declaration lines; 19 integration files/94 declaration lines; frontend 30 files/107 test declaration lines. ML test file/function totals M01 1/2, M02 1/7, M03 6/38, M04 2/9, M05 4/23, M06 7/39. Parameterization expands counts; not a unique collected or passing test total. Final exact collection/execution pending. Do not sum repeat runs.

Scoped physical LOC including blank/comment lines, excluding `.test.*`, migrations, notebooks, docs, build and binary data: `.py/.ts/.tsx/.css` under backend/app (137 files/11,013), frontend/src (104/9,410), and six ML src trees (17/691,2/106,7/1,569,3/702,7/809,18/1,431) = **295 files / 25,731 lines**. Six inference services + gateway = seven Python app services; frontend and DB additional. 13 migrations, 33 concrete frontend route patterns, 124 source API operations, 38 M03 classes, M01 22 crops, M02 16 crops/19 classes. No precise live DB count or production claim.

## 9. Master scope reconciliation

| Feature | Primary status | Release disposition |
|---|---|---|
| F01 | CONFIGURATION REQUIRED | SMTP lifecycle A01; prior core auth |
| F02 | IMPLEMENTED | dashboards current acceptance |
| F03 | IMPLEMENTED | GIS revision/mobile acceptance |
| F04 | IMPLEMENTED | owner field timeline |
| F05 | COMPLETE | M01 verified scoped |
| F06 | COMPLETE | M02 verified scoped |
| F07 | COMPLETE | M03 qualified and owner GIS acceptance; release regression |
| F08 | CONFIGURATION REQUIRED | live weather A03 |
| F09 | IMPLEMENTED | official import, readback/browser |
| F10 | IMPLEMENTED AND OWNER BROWSER VERIFIED (pilot scope) | nearby search verified; nationwide coordinates intentionally deferred; exact DB readback and release regression pending |
| F11 | IMPLEMENTED | marketplace lifecycle |
| F12 | IMPLEMENTED | public coarse radius |
| F13 | IMPLEMENTED | messaging and notifications |
| F14 | IMPLEMENTED | inquiry not reservation |
| F15 | PARTIAL | favorites delivered, richer quality/multi-images deferred |
| F16 | DEFERRED | reservation/order policy |
| F17 | IMPLEMENTED | analytics/timeline |
| F18 | IMPLEMENTED | audited admin |
| F19 | COMPLETE | published catalogue owner verified; exact 15-key readback and release regression |
| F20 | DEFERRED | generative RAG |
| F21 | PARTIAL | visual/a11y/security/release |
| F22 | DEFERRED | payment/KYC/logistics |
| F23 | DEFERRED | verified ratings/disputes |
| F24 | IMPLEMENTED | M04/M05 bounded candidates, M06 research complete and historical-only approved initial mode; rights + current acceptance |
| F25 | DEFERRED | localization/offline/PWA/SMS |
| F26 | DEFERRED | satellite/IoT/agronomist |
| F27 | DEFERRED | finance/contracts/logistics |

R00 COMPLETE historical audit; R01 COMPLETE prior G1; R02 IMPLEMENTED GIS; R03 COMPLETE M01/M02 prior; R04 COMPLETE research within owner-revised scope (not original six qualified trained models); R05 PARTIAL weather/mandi/nearby; R06 IMPLEMENTED commerce; R07 PARTIAL governance/corpus; R08 PARTIAL integration exists but UX/browser/rights; R09 NOT STARTED final release gate (earlier stabilization done); R10 NOT STARTED production deployment. G1 historical pass, current regression pending; G2 pending complete product-slice E2E; G3 pending bounded revised scope / rights / actual integration acceptance; G4/G5 not accepted. No scope deletion or new functionality. Next see task register, roadmap and consolidated acceptance plan. Supersede outdated pending training/acquisition, five-note catalogue, 011/012 head, no-import, proposal-only UI and stale test counts. Retain all historical documentation. Audit limitations: no direct current DB, mail, provider, browser, artifact rehash, live route collection or full source security execution; unknowns remain explicit.
