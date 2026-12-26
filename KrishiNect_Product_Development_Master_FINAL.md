# KrishiNect — Product Development Master Plan

**AI-Powered Smart Agriculture & Farmer Ecosystem Platform**\
**Product owner:** Meghna Tomar\
**Document version:** 2.0 FINAL (six-module ML scope owner-confirmed; remaining business/provider decisions subject to R00)\
**Baseline date:** 26 December 2026 (IST)\
**Target:** feature and verification freeze by 29 December; deployment and production acceptance 30–31 December 2026\
**Repository:** `D:\projects-personal\krishinect-smart-agriculture-platform`\
**Audience:** Product owner, ChatGPT (architecture/review), Claude (platform engineering), Codex (ML notebooks and integration), and future contributors.

> **How to use this document:** This is the single consolidated product-development specification and execution plan, not a claim that every listed feature exists. Read §§1–5 before coding; use §§6–15 to implement individual capabilities; follow §§16–21 for technical contracts and release gates; run the phases in §22 and the parallel schedule in §23. Reconcile the plan with the repository's authoritative roadmap and tracking documents first. Do not replace working code or mark a task done merely because it appears here.

## Contents

1. Product vision, problem and strategy
2. Product users, use cases and business rules
3. Release scope and roadmap priorities
4. Historical implementation baseline and evidence
5. Architecture and engineering principles
6. Authentication, identity and account lifecycle
7. Farmer workspace and field records
8. GIS, spatial intelligence and farm management
9. Agricultural ML: crop and fertilizer recommendations
10. Agricultural ML: plant disease detection, crop yield prediction, irrigation intelligence and mandi price forecasting
11. Weather intelligence and farm advisory
12. Mandi price and market intelligence
13. Crop exchange, transaction workflow and buyer workspace
14. Messaging, notifications and moderation
15. Agricultural knowledge hub, analytics and admin
16. UI/UX and frontend information architecture
17. Data model, spatial schema, API and integration contracts
18. Security, privacy, resilience and operating standards
19. Testing, ML validation and release acceptance
20. Deployment, infrastructure and operations
21. Measurement, product validation and positioning
22. Dependency-ordered implementation phases
23. Execution calendar, delegation and Git workflow
24. Full release checklist, risks and decision register
25. Source and evidence register

---

# 1. Product vision, problem and strategy

## 1.1 Product identity

KrishiNect is a location-aware, AI-powered agricultural decision-support and crop-exchange platform for farmers and agricultural buyers. It connects the farmer's workflow from land registration to planning, crop health, market discovery and sale.

The product should feel like **one farmer operating workspace**, not a landing page linking unrelated machine learning demos. A field is a persistent object that connects its spatial boundary, crop cycle, observations, model recommendations, local conditions and market activities. A buyer can discover available produce, evaluate listing information and initiate a structured exchange with farmers.

**Core promise:** Give a farmer a place to map and understand their land, make informed decisions, track agricultural activities and connect to relevant buyers and markets, while communicating the evidence and limitations behind the recommendations.

**Differentiation:** meaningful integration, location-aware intelligence, longitudinal field history and transparent decision support. Individual capabilities already exist in the market. Do not claim that KrishiNect invented crop recommendation, Leaflet maps or agricultural marketplaces; the differentiated product is the interconnected experience and engineering.

## 1.2 Problems to address

| Problem | Product response | Expected user value |
|---|---|---|
| Fragmented agricultural information | unified dashboard and farm workspace | fewer disconnected workflows |
| Choosing crops from soil and climate information | validated crop model, explainability and history | better-informed planning, not guaranteed yields |
| Choosing fertilizer | independent fertilizer inference with appropriate inputs | decision support with explicit limitations |
| Identifying visible crop disease symptoms | multi-crop image classification and Grad-CAM | quick screening and follow-up with appropriate experts |
| Knowing the size and context of a farm | editable geographic field boundaries and computed area | reliable field records |
| Conditions vary by region | location-specific weather, mandi and marketplace discovery | relevant information rather than generic defaults |
| Difficulty finding buyers or comparing markets | searchable crop exchange, price history and proximity | structured discovery and negotiation |
| Limited visibility into activities | field timeline, analytics, notifications | traceable decisions and events |
| Agricultural knowledge is difficult to locate | curated, cited knowledge retrieval | accessible and verifiable guidance |

## 1.3 Product goals and non-goals

Goals:
- A completed, deployed, usable flagship portfolio product.
- Real persisted workflows and observable, tested integrations; no fake commodity prices, transaction counts, users or model predictions.
- Preserve already trained crop/fertilizer models and complete all four remaining independent modules (disease, yield, irrigation, mandi price forecasting); all M01–M06 belong to the December release scope.
- Make GIS an operational layer with real PostGIS queries, not a decorative map.
- Demonstrate a coherent farmer-to-buyer workflow and trustworthy advisory experience.
- Build on existing code, use a modular design, and leave a credible base for startup development.

Non-goals for December release:
- Guarantee agricultural success, detect every pest/disease, replace laboratories, agronomists or farm-specific expert assessment.
- Provide unvalidated fertilizer/pesticide dosages, medical-style diagnosis claims, or promises about market returns.
- Build a nationwide operating marketplace, payment processor, lending platform, logistics company or government-integrated service in four days.
- Introduce models beyond the six agreed ML/DL modules simply for resume breadth; no seventh standalone weather model required.
- Replace working infrastructure with a larger microservice architecture, mandatory Kubernetes, or paid proprietary core AI APIs.
- Present a public pilot as a fully regulated, commercially validated startup.

## 1.4 North-star workflow

1. Farmer creates an account and completes profile.
2. Registers a farm and maps one or more fields.
3. Selects a field and records observable soil/crop attributes.
4. Requests crop recommendation; saves result and explanation.
5. Starts or updates crop cycle; obtains fertilizer recommendation where required input data is available.
6. Views field-related weather and advisory information; runs crop yield prediction and irrigation intelligence with valid, available context and saves results.
7. Uploads a leaf image when symptoms appear; records the result at a point in a field.
8. Reviews a chronological field history and knowledge articles.
9. Checks actual mandi sources, views backtested mandi price forecasts with horizon/uncertainty, and finds relevant nearby markets/buyers.
10. Publishes available produce with quantity, price, unit, availability and appropriate coarse location.
11. Buyer discovers produce, sends an inquiry or purchase request, communicates with farmer.
12. Both parties see the resulting status and notifications; farmer views actual activity analytics.

This is the primary end-to-end acceptance demonstration. A flow may be split into multiple user sessions, but the same underlying IDs and persisted records must connect it.

---

# 2. Users, use cases and business rules

## 2.1 Roles and privileges

| Role | Primary goals | Permitted scope |
|---|---|---|
| Visitor | understand product, view permitted discovery content | public pages and explicitly public active listings/market data only |
| Farmer | manage farm/fields, obtain recommendations, publish produce, communicate | own farms, observations, predictions, farmer profile/listings; own conversations and requests |
| Buyer | discover produce, compare availability, contact farmers, manage inquiries | permitted listings/public market data, own favorites/inquiries/conversations |
| Administrator | moderate platform and data integrity | explicitly authorized operational functions, narrowly scoped records, audited changes |
| Background/system worker | import validated data, run scheduled cleanup if implemented | service-specific permissions; no unrestricted impersonation |

Registration creates farmer or buyer only. Admin roles must never be obtainable from public form input or generic profile updates. Server-side authorization is mandatory; UI hiding is only convenience.

### Farmer use cases
- First-time registration, verification if configured, profile setup with optional location.
- Manage multiple farms and fields, boundary edits, archived fields/history.
- Select a field for context or run a recommendation without one when permitted.
- Record crop-cycle context and actual observed information; no guessed soil test values.
- Visit a field page to understand its status, weather and historic predictions.
- Save, update or discard an observation after reviewing a disease result.
- Create listing, publish only valid data, manage status, answer inquiries.
- Receive notifications and use search/filtering to retrieve previous activities.

### Buyer use cases
- Browse active crop listings by name/category, price range, unit, location and availability.
- View a listing's information, seller public profile and reported location where consent permits.
- Set a manual or consented location and search by radius.
- Save listing (if approved in release scope), send request or message; view status.
- Never see a farmer's confidential farm boundary, raw observations, email or home location.

### Admin use cases
- View basic operational totals and data freshness.
- Review reports, hide inappropriate listings, suspend/reactivate accounts using a reason.
- Manage approved categories and traceable data ingestion where enabled.
- Review moderation/audit events without bulk exposure of private messages or field geometry.
- Maintain documented escalation policy and last-admin safety.

## 2.2 Domain policy defaults (proposals to confirm during Phase R00)

- **Field privacy:** exact boundaries and geotags private; share only a deliberately supplied public market location or coarse locality. No automatic public exposure of private coordinates. A user's device location is optional and request-scoped unless saved with consent.
- **Units:** preserve model input units exactly. Use explicit listing quantity units (e.g., kg, quintal, tonne), prices with currency and per-unit basis; do not compare incompatible units. Persist canonical GIS area in square meters; render hectares/acres with defined conversion.
- **Currency:** INR for initial India-focused product. Use decimal / fixed precision, not floating-point monetary amounts.
- **Time:** storage and API timestamp conventions UTC/ISO 8601; local display Asia/Kolkata or user timezone. Market observation date and forecast validity are distinct from ingestion time.
- **Transactions:** December minimum is a genuine persisted inquiry/purchase-request and contact workflow, not real-money payments or a claim of sale. If accept/fulfill states are implemented, define stock reservation and cancellation before coding; otherwise label interest only.
- **Agricultural suggestions:** display source, input context, uncertainty and limitations. User decides actual actions; high-impact chemical advice requires verified sources and appropriate professional confirmation.
- **Deletion:** avoid silent cascade deletion of meaningful historic data. Archived fields/listings should generally retain linked authorized history; privacy deletion process is separate and documented.
- **Data provenance:** live, stale, imported historical, demo/test and unavailable must be distinguishable.
- **Accessibility:** mobile usability, keyboard access, sufficient contrast, meaningful errors and labels are release requirements.

---

# 3. Release scope and roadmap priorities

## 3.1 Priority definitions

- **R1 MUST:** release-critical capability or gate. Missing means incomplete advertised release; resolve or explicitly change the release label/scope.
- **R1 TARGET:** important product feature intended if dependencies and time allow; implement only after MUST gates. If unavailable, hide or clearly label the limitation.
- **R2:** future product enhancement; still part of master vision, not a December obligation.
- **Approval:** policy, data rights, spending, sensitive or irreversible operations require owner decision.

The owner confirmed M01–M06 are all December MUST workstreams; none may be silently removed or relabeled TARGET to meet the deadline. The remaining priorities and policy details are recommended pending R00 confirmation, particularly RAG, transaction depth, admin operations and data providers. Weather intelligence is a provider/rules system; the Knowledge Hub/RAG is a separate intelligence capability, not a seventh trained agricultural predictor.

## 3.2 Product capability matrix

| ID | Capability | Proposed priority | Required release evidence |
|---|---|---|---|
| F01 | Identity, profiles, farmer/buyer role isolation, session lifecycle | MUST | real login/refresh/logout + cross-role tests |
| F02 | Farmer and buyer dashboards | MUST | live totals, loading/empty/failure UI |
| F03 | Private farms and fields, editable geometry, validated area | MUST | PostgreSQL/PostGIS persistence + mobile map test |
| F04 | Field crop-cycle and observation history | MUST | owner-scoped persistent timeline |
| F05 | Crop recommendation + explanation + history | MUST | preserved artifact, actual inference and linked result |
| F06 | Fertilizer recommendation + history | MUST | preserved artifact, exact input contract |
| F07 | Multi-crop disease detection + Grad-CAM + geotags | MUST (ML gating) | held-out evaluation, real service, field linkage |
| F08 | Farm/location-specific weather | MUST capability; live provider conditional | provider rights, current/stale/disabled UI |
| F09 | Mandi prices, filters, history and source | MUST capability; live source conditional | real dated provenance or clearly unavailable/historical |
| F10 | Nearby mandi discovery and distance filters | MUST | coordinates with provenance, spatial query tests |
| F11 | Public marketplace, listing lifecycle, search, images | MUST | real creation → publish → buyer browse |
| F12 | Distance-based listing discovery | MUST | public consented location, GiST-backed radius query |
| F13 | Messaging and notifications | MUST | real participants, persisted read state, atomic event |
| F14 | Persisted buyer inquiry / purchase request | MUST | create/respond/cancel/status via two accounts |
| F15 | Favorites, richer quality/grade detail, multiple images | TARGET | persisted user data and validated image lifecycle |
| F16 | Stock reservation, accepted order/fulfillment flow | TARGET pending policy | concurrent acceptance/cancellation tests |
| F17 | Farmer/buyer analytics and field timeline | MUST | owner-correct totals, verified definitions |
| F18 | Basic admin/moderation/audit controls | TARGET; secure minimum required | admin-only operations tested; no public admin grant |
| F19 | Cited agriculture knowledge hub and retrieval | TARGET; high differentiation | approved corpus + retrieval benchmark + working UI |
| F20 | Grounded local-model generative RAG | TARGET if affordable/runtime ready | citations, insufficient evidence, bounded latency |
| F21 | Mobile/responsive, a11y, logs, security, deployment | MUST | recorded release gate |
| F22 | Real payments/escrow/refunds, KYC, logistics | R2 | separate commercial/legal/security approval |
| F23 | Verified post-transaction ratings/reviews, dispute workflow | R2 (TARGET only after order policy verified) | authenticated completed-transaction restriction |
| F24 | Additional ML trilogy: M04 yield prediction, M05 irrigation intelligence, M06 mandi price forecasting | MUST (owner-confirmed) | individually licensed/traceable datasets, leakage-safe validation, real versioned inference, integrated results/history and production smoke |
| F25 | Multilingual Hindi/regional languages, offline/PWA, push/SMS | R2 (simple language improvements in R1) | translation quality/offline/privacy checks |
| F26 | Satellite, satellite NDVI/remote sensing, IoT/sensors, external agronomist network | R2 | data rights, domain validation |
| F27 | Advanced farm finance, contracts, logistics, business operations | R2 | discovery, risk and feasibility approval |

Do not assume repository scaffold folders named irrigation-engine, price-forecasting, weather-intelligence or yield-prediction imply working models. M04–M06 are mandatory development workstreams, with current implementation/dataset state pending audit. To protect the deadline, use a minimum viable validated model and one consolidated notebook per unfinished module rather than expansive model searches. All six must have separate acceptance evidence; blockers require explicit escalation and a revised plan, not silent deferral.

## 3.2a Six-model release register (owner-confirmed)

| Model | Problem / learning type | Historical state | Latest release commitment |
|---|---|---|---|
| M01 Crop Recommendation | supervised multiclass classification; Extra Trees + SHAP | trained/integrated historically | preserve artifact; verify full field-context flow |
| M02 Fertilizer Recommendation | supervised multiclass classification; Extra Trees | trained/integrated historically | preserve artifact and exact contract; verify field-context flow |
| M03 Plant Disease Detection | image classification; PyTorch CNN, practical transfer learning if feasible, Grad-CAM | existing preprocessing notebook complete; model unverified | one consolidated remaining-work notebook; evaluate, export, API, field observation |
| M04 Crop Yield Prediction | supervised regression; naive baseline vs tree ensemble | no verified model or dataset in current evidence | one consolidated notebook; qualified region/crop/season prediction, uncertainty; API and field context |
| M05 Irrigation Intelligence | supervised classification/regression with defensible observed labels; agronomic guards | no verified model or dataset in current evidence | one consolidated notebook; irrigation decision-support with explicit bounds/limitations; API and saved field history |
| M06 Mandi Price Forecasting | time-series forecasting with historical-only features | no verified model or dataset in current evidence | one consolidated notebook; backtested series forecasts, interval/limitations; API and mandi UI |

**Separate intelligence systems:** location-specific weather integration (provider data and transparent advisory rules) remains part of F08; cited knowledge search and evidence-grounded RAG remain F19–F20. Neither is counted as one of the six trained agricultural model modules. All six model rows remain individually tracked through production.

**Notebook compression policy:** retain current M01/M02 notebooks/artifacts and existing executed M03 preprocessing notebook. Create at most four new primary notebooks, one per pending module, rather than a separate notebook for EDA, modeling, evaluation, explainability or packaging. The notebooks contain clearly separated, restartable sections and write reproducible artifacts/manifests. Small reusable scripts/modules and tests are encouraged; a notebook is not the service runtime. No redundant theory notebooks; technical study guide after release.

## 3.3 Feature completeness contract

A feature is done only when all relevant elements exist:
- Approved requirements and behavior (including failure/empty/authorization cases).
- Persistence and migration where data exists.
- Backend validations and authenticated API.
- UI states and actual client integration.
- Automated regression/integration tests.
- Real local acceptance and, for deployed features, production smoke evidence.
- Documentation, limitation, owner-approved provider/usage policy where relevant.

---

# 4. Historical implementation baseline and evidence

## 4.1 Status vocabulary

- **IMPLEMENTED:** source existed in a previous report; not necessarily current.
- **VERIFIED (historical):** recorded tests passed under specific historical conditions.
- **PARTIAL:** capability exists but missing elements/verification.
- **IN PROGRESS:** active development with known completed steps.
- **PLANNED/PLACEHOLDER:** not a demonstrated capability.
- **BLOCKED:** a specific prerequisite prevents work.
- **RELEASE READY:** current code + relevant local and production verification; only after release gate.

No repository checkout was available for fresh code inspection when this specification was created. Start with a read-only repository audit. Dates and test counts below are *historical* and should not be added together into a new total.

## 4.2 Known baseline

| Area | Last known factual status | Verification / next step |
|---|---|---|
| Foundation | React/TS frontend, FastAPI/SQLAlchemy backend, migrations, PostgreSQL/PostGIS, independent inference folders | confirm all paths/dependencies |
| Git | 11 Dec read-only audit: main at `734c59f`, earlier `6e66706` crop, `aa66f1d` auth/M1, `8d46b64` initial; 85 modified tracked files, 33 untracked at audit. Later Phase 04 report referenced 172 dirty paths | inspect live tree; do not reset/overwrite or assume pushed |
| Stabilization | A1 safe errors/config, A2 startup migration/seed separation and test gating, A3 domain integrity constraints | compare current docs and actual migration chain |
| Test DB | disposable PostgreSQL 18.4/PostGIS 3.6.2 historically verified, 32/32 backend tests at Dec 12 checkpoint; originally targeted PG16/PostGIS3.4 not independently proven | reacquire isolated credentials; verify deployment version separately |
| Auth | foundation and RBAC; later lifecycle reports include refresh rotation/replay, logout, verification/reset/change, rate limiting and frontend refresh | inspect exact implementation, prove live auth/production config |
| Phase 04 | dashboards, listing lifecycle/validation, messaging polling, notification paging/read synchronization | 56 database-backed tests and browser verification blocked by isolated credentials in last Phase 04 report; phase not closed |
| Security/frontend | 66 passed/2 skipped earlier; 73 security, 34 frontend at later checkpoint; 123 Python files compiled without syntax errors after placeholder docstring fix | rerun complete current suite; account for skips |
| Crop M01 | trained/integrated Extra Trees, 22 classes, reported macro F1 0.996966, SHAP, service port 8001 | preserve artifacts, verify evaluation records and service readiness |
| Fertilizer M02 | trained/integrated Extra Trees, 4,513 rows, 19 classes, 9 raw/33 encoded inputs, macro F1 0.971207, accuracy 0.954596 | preserve exact artifact/inputs; verify final records |
| ML tests | 13 crop and 7 fertilizer passed at later platform checkpoint | rerun, don't aggregate duplicated test results |
| Disease M03 | PlantVillage dataset audit, preprocessing, group-aware splits and loaders complete; no final model evidenced | train custom CNN, compare feasible transfer baseline, select, package, integrate |
| Yield M04 | no verified dataset/model/inference evidenced | source and label audit, regression baseline, group/time holdout, artifact/service/UI |
| Irrigation M05 | no verified dataset/model/inference evidenced | defensible measured label audit, baseline, grouped/time validation, agronomic safeguards, artifact/service/UI |
| Mandi forecasting M06 | no verified history-based model/inference evidenced | source series, chronological splits/backtest, baseline, forecast intervals, artifact/service/UI |
| GIS | `farm_location.py`, migration 001 PostGIS/GiST, geometry schemas/validators/service/maps router and FarmMap UI in 11 Dec audit | actual farm/field representation, area, edits, spatial queries, history and live GIS tests |
| Mandi | query/filter/history/dashboard and explicit demo seeds; no confirmed licensed live ingestion | source/provenance, real coordinates, location discovery, freshness |
| Weather | provider adapter, cache/stale handling, owner-scoped farm routes; provider disabled by default | confirm config and rights; verified live data only |
| Analytics | listing/farm statistics and frontend; absent order/revenue backing | exact metric definitions and DB-backed tests |
| Admin | role guard, no registered admin router/UI at 11 Dec audit | inspect changes; minimal moderation and audit scope |
| RAG | assistant folders placeholders at audit | curated sources, retrieval and citations; generation conditional |
| Deploy | not confirmed | deploy only after release readiness |

## 4.3 Existing code/document starting points (verify before editing)

- `roadmap.md` — authoritative original phase plan (historically phases 0–20; exact labels must be read).
- `docs/roadmap.md`, `docs/engineering/IMPLEMENTATION_LOG.md`, `MANUAL_ACTIONS.md`.
- `docs/engineering/REPOSITORY_AUDIT.md`, `PRODUCTION_READINESS.md`, `TESTING_STRATEGY.md`, `ADMIN_REQUIREMENTS.md`.
- `backend/app/main.py`, `core/dependencies.py`, `core/config.py`, `core/errors.py`.
- Routers: historically auth, farmers, buyers, crops, maps, recommendations, fertilizer_recommendations, weather, mandi, analytics, messages, notifications.
- Services, models, schemas, `ai_modules/`, `utils/geo_utils.py`, `utils/uploads.py`, `backend/tests/`, `backend/security_tests/`.
- Alembic historical chain `001_initial`, `002_marketplace_mandi`, `003_domain_integrity_constraints`; later revisions likely; inspect `alembic heads/history` before new revision.
- `frontend/src/pages/`, `routes/AppRoutes.tsx`, dashboard and feature pages, API client/services, test configurations.
- `ml-services/crop-recommendation/`, `ml-services/fertilizer-recommendation/`, `ml-services/disease-detection/`, assistant/other scaffold folders and training notebooks.

---

# 5. Architecture and engineering principles

## 5.1 Logical target architecture

```mermaid
flowchart LR
    VIS[Visitor / Farmer / Buyer / Admin] --> WEB[React + TypeScript]
    WEB -->|HTTPS REST| API[FastAPI application]
    API --> AUTH[Identity + RBAC]
    API --> FARM[Farm / GIS / field timeline]
    API --> MARKET[Marketplace + requests + messaging]
    API --> DATA[Weather + mandi + knowledge]
    API --> INT[ML adapters]
    AUTH --> DB[(PostgreSQL + PostGIS)]
    FARM --> DB
    MARKET --> DB
    DATA --> DB
    INT --> DB
    INT --> CROP[Crop inference API]
    INT --> FERT[Fertilizer inference API]
    INT --> DISEASE[PyTorch disease inference API]
    INT --> YIELD[Yield inference API]
    INT --> IRRIGATION[Irrigation inference API]
    INT --> PRICE[Mandi forecast inference API]
    API --> STORE[(Persistent image/media storage)]
    DATA --> PROVIDERS[Approved weather + market data sources]
    DATA --> IDX[(Approved knowledge index)]
    DATA -. optional .-> LLM[Local/self-hosted generation runtime]
    JOB[Explicit import/scheduled tasks if needed] --> DATA
    API --> OBS[Logs, health and metrics]
```

The primary backend stays a modular application unless the existing architecture dictates otherwise. Preserve independently versioned FastAPI inference contracts, private network boundaries and existing M01/M02 services; M04–M06 lightweight models may share a process only where resource measurements justify it, with separate readiness/artifacts/routes. External users do not call inference endpoints directly. Offline training never runs inside the application runtime.

## 5.2 Technology decisions

| Layer | Existing / agreed | Requirements and proposed decisions |
|---|---|---|
| Web | React, TypeScript, React Router; existing API layer and build tooling | retain existing styling, add tested map/feature components, no frontend rewrite |
| API | Python 3.12 local history, FastAPI, Pydantic, async HTTPX | typed DTOs, consistent errors, bounded request/response sizes |
| Persistence | PostgreSQL, SQLAlchemy, Alembic | real relational constraints, versioned migrations, explicit transactions |
| Spatial | PostGIS, GeoJSON WGS84, Leaflet | geography for meter distances/area; GiST indexes verified with queries |
| Auth | JWT + bcrypt, RBAC | preserve implemented token/session semantics; no client-only permission enforcement |
| Classical ML | pandas, NumPy, scikit-learn Extra Trees, SHAP, Joblib | preserve pinned reproducible artifacts; separate service per model |
| Disease ML | PyTorch, PIL / torchvision as appropriate | CNN baseline first; feasible transfer learning; Grad-CAM; CPU-first |
| Yield / irrigation ML | pandas, NumPy, scikit-learn; CPU-friendly regression/classification ensembles | real labels, frozen grouped/temporal validation; preprocessing pipelines; qualified artifact |
| Price forecasting | pandas, NumPy, scikit-learn lagged regression or lightweight statistical forecasting as justified | historical-only features, naive/seasonal baseline, rolling-origin backtest, forecast horizon and bounds |
| Geographic and market data | provider adapter and imported datasets | licensed traceable sources, bounded cache, stale/disabled behavior |
| Knowledge retrieval | planned document corpus + embeddings and/or lexical retrieval | choose compact practical index; model-agnostic interface; local model only if viable |
| Storage | existing bounded local image uploads | production persistent media or approved object storage, private vs public access separation |
| Testing | pytest, DB-gated integration, frontend Vitest/Testing Library/axe | Linux CI for Windows limitations, browser E2E, real PostGIS |
| Deployment | Docker deferred locally; native services/venvs | no Docker required on laptop; cloud build/container images optional only if useful and approved |
| Ops | logging/config existing; monitoring pending | readiness dependency checks, request IDs, backups, error/latency visibility |

Avoid adding Redis, Celery, vector DB, Kafka, Kubernetes or a separate orchestration framework by default. Use the smallest verified architecture satisfying actual requirements. An asynchronous worker/job table or managed scheduler may be added if provider ingestion or inference requires durable execution; define job semantics first.

## 5.3 Component responsibilities and trust boundaries

- **Browser:** input validation for UX, state, routing, maps and accessibility. Never trusted for roles, ownership, price calculations, area, ML confidence or state transitions.
- **API:** validates identity and object-level permissions, authoritative business rules, persistence, safe external calls, stable error contracts and provenance.
- **Model services:** validated model-specific inputs; load approved artifacts at startup once; deterministic versioned predictions; no user authorization logic beyond private/service boundary where required.
- **Database:** authoritative persistent state; foreign keys, check/unique constraints, transaction isolation and spatial query execution.
- **Provider adapters:** timeouts, quotas, provenance, normalized units, stale semantics and source-specific errors; no secrets in client.
- **Storage:** validated, re-encoded images; random keys; media authorization based on purpose and ownership; no executable upload path.
- **Knowledge index:** approved documents, source/version metadata; treat retrieved content as untrusted, not instructions.
- **Jobs:** explicitly triggered/authorized, bounded retries only on transient failures, idempotent writes and visible errors.
- **Observability:** record technical metadata without tokens, private geometry, raw IP-derived location, image contents or private messages in general logs.

## 5.4 Environments

Local development (Windows PowerShell + venv + native PostgreSQL/PostGIS); separate isolated test DB; CI Linux; staging/production cloud if feasible. Never point automatic tests at dev or prod. Environment variables hold configuration/credentials; provide `.env.example` placeholders without real secrets. Preserve lock files and actual runtime version inventory.

Do not force an architecture migration, paid AI dependency or cloud service selection before verifying constraints (especially cost, PostGIS support, CPU/RAM and persistent storage).

---

# 6. F01 — Authentication, identity and account lifecycle

**Baseline:** identity/profile/roles existed; later lifecycle implementation reported. Verify before adding anything.

## 6.1 Functional requirements

- Registration: farmer/buyer, required validated account fields, case-normalized unique identity; never allow self-assigned administrator.
- Login: verify credentials securely, distinguish verification/disabled state without account enumeration; role-aware redirect.
- Email verification and password reset: expiring, single-use purpose-bound token; no raw token in logs; invalid/expired/used responses; generic recovery acknowledgement.
- Access/refresh session flow: respect existing token contract, rotation, revocation/replay protection; revoke sessions at logout/password reset/suspension as policy requires. Concurrent refresh handling tested to avoid accidental logout loops.
- Profile: farmer/buyer-specific fields, editable safe fields, optional region/language/location preferences; do not expose private location to public APIs.
- Logout/current session, optionally revoke all sessions, password change; invalidated tokens must not retain access beyond explicit token validity policy.
- Rate-limit login, registration, reset, verification, message sending and expensive prediction endpoints.
- Production email: only activate actual SMTP/provider after owner approves credentials and delivery terms; do not display "sent" on failure. Development test mail is clearly test-only.
- Public/minimal profile contract for buyers; email/phone only when consented and necessary.

## 6.2 Technical implementation and testing

Audit auth router/service, existing refresh/session model/migration, config, CORS, error handling and frontend interceptors. Preserve current contract; add only missing lifecycle paths. Use transactions for token rotation/revocation and DB unique constraints for registration concurrency. Store secrets outside repository. Never create admin from fixtures in production startup.

Acceptance:
- [ ] Farmer and buyer register, authenticate and see correct navigation.
- [ ] Invalid, duplicate, suspended and expired requests handled safely.
- [ ] Real refresh/replay/concurrent sessions, logout, reset/change and verification tests pass.
- [ ] Farmer A cannot access Farmer B private data; buyer cannot access farmer-only operations; admin-only routes fail closed; direct HTTP tested.
- [ ] Frontend refresh works without infinite retry; errors and logout handled consistently.
- [ ] Deployment verifies HTTPS, CORS, cookies/token handling, headers, rate limits and email behavior.

# 7. F02/F04 — Farmer workspace, fields, crop cycles and activities

## 7.1 Farmer profile and dashboard

Provide current farm count, actual mapped area, active field/crop cycles, latest recommendations/observations, location-specific conditions, active listings, open buyer requests and unread notifications. Show only metrics supported by backing records. Distinguish "No fields yet" from network error and "No market data" from zero price.

Quick actions: add farm/field, request recommendations, diagnose crop leaf, view weather/mandi, create listing. Recent timeline is scoped to owner and preserves link to the underlying record.

## 7.2 Farm and field data

Inspect existing `farm_location` domain before deciding whether to extend or add normalized `farms` and `fields`. Recommended logical structure:
- Farm: owner, display name, optional location point/locality, timestamps, active/archive state.
- Field: farm parent, owner derived from farm, display name, geometry, calculated area, revision/version, archived state, optional notes.
- Crop cycle: field, crop name/reference, season/sowing/expected harvest dates if provided, state (planned/active/harvested/closed), actual harvest and unit if recorded.
- Soil observation: field, observed time/source, nutrient values with units and optional pH, notes. Never fabricate missing values.
- Farm activity: field, event type, user-entered time, source object link and optional notes.

Single-field recommendation history is **not** a separate model training task. Store actual model output and the feature context; if a field is not supplied, allow personal history without pretending recommendations correspond to a saved field. Preserve explicit field assignment and original model version. If a field's geometry changes, historic observations retain original coordinates and optional field revision.

## 7.3 Timeline and editing

A sortable, paginated field timeline should unify crop cycles, recorded observations, crop/fertilizer recommendations, disease detections and user notes as typed events. Prefer a structured derived query across source tables over duplicate untrusted counters. Avoid exposing an ML result from another user's field through a guessed ID.

Allow owner to add, edit or archive records with policy-defined history. Edits to human-entered observations are distinguishable from immutable original inference outputs. No implicit inference re-run when weather or field geometry changes.

Acceptance:
- [ ] Farmer creates farm, two fields, active crop cycle, note and observation; reload persists all.
- [ ] Field page links to relevant GIS, predictions, weather and activity.
- [ ] Dashboard totals derive from authorized records, not seeded values.
- [ ] Invalid dates, missing units, cross-owner IDs and archived-state rules tested.
- [ ] Archiving a field does not silently remove history; view remains owner-scoped.

# 8. F03/F10/F12 — GIS and geospatial intelligence

**Priority:** central product differentiator. Existing map foundation and PostGIS must be audited, not rewritten.

## 8.1 Field mapping UX

- Map with available, appropriately licensed basemap and visible attribution; user can pan/zoom and optional GPS center with consent/manual fallback.
- Create named farm and one or more field polygon boundaries. Allow point-based records where existing domain/legacy data requires it, but indicate point has no mapped area.
- Draw and edit polygon vertices, cancel edit, save only valid geometry; visible selected field and list. Support existing Point/Polygon/MultiPolygon APIs without changing semantics casually.
- Deleting a draft drawing does not delete a persisted field. Archive existing field with confirmation; preserve historical links.
- Show server-calculated area (m², hectare, acre), shape revision and loading/error feedback. UI estimated area may preview, but authoritative value is from PostGIS.
- Zoom to saved extent; offer map-independent accessible list/form and location input on mobile.
- Import GeoJSON if existing import facility supports it; bound feature count and payload/vertices; validate all features and make rollback semantics explicit. Export only owner's authorized geometry/data if feasible.

## 8.2 Coordinate and validation contract

Use GeoJSON in WGS84 SRID 4326 with coordinate order **longitude, latitude**. Validate finite numeric values and -180..180 longitude / -90..90 latitude limits. Interpret geometry type explicitly. Polygon rings closed, at least valid distinct vertices, non-zero area, no self-intersection; honor holes and MultiPolygon support only where validated. Reject unsupported geometries and overly complex inputs with a safe 4xx error; don't silently repair user geometry into a materially different field.

PostGIS remains final validation authority: valid geometry/SRID/type, appropriate area and bounded complexity. Check geometry after DB conversion; use defensive transactions. Do not add blanket constraints that break existing valid legacy data without migration review. Owner references enforced on every read/update/delete/import and spatial search.

### Operational spatial query design

| Task | Proposed PostGIS operation | Important detail |
|---|---|---|
| Field area | `ST_Area(geom::geography)` | returns geodesic m² for appropriately constrained SRID/shape |
| Point containment | `ST_Covers(field.geom, point)` or documented equivalent | define boundary behavior; do not assume inside iff bbox overlaps |
| Map extent | bbox intersection + exact spatial predicate where needed | bound viewport and results |
| Nearby mandi/listing | `ST_DWithin(location::geography, origin::geography, radius_m)` | radius in meters, not degrees |
| Distances | `ST_Distance(location::geography, origin::geography)` | consistent unit and stable distance + ID sort |
| Map center / representative point | stored valid point or point-on-surface where appropriate | centroid can be outside concave field; never publish derived private point automatically |
| Index | GiST on geometry; geography expression or geography index for geography predicates as appropriate | verify query expression matches index; EXPLAIN on representative synthetic data |

Spatial indexes, foreign keys and owner/status/date filters should work together. Measure query plans on a realistically sized disposable synthetic dataset, not just tiny tables. Define max radius and pagination (recommend bounded configurable values; tune after measurement). No unbounded nearest-neighbor DB query. Return clear "location not available" for records without valid coordinates; they can still be browsed using non-spatial filters.

## 8.3 Location privacy and feature links

- Field-level recommendations: save `field_id`, model/version, inputs, time and result (M01/M02/M04/M05, and M03 via observation); history visible from map popup/field detail. M04 scope and M05 actual measurement units remain explicit; M06 forecast uses authorized market/series coordinates not private farm geometry.
- Disease observations: user can drop/select valid point; optional "within selected field" rule using server spatial check. If point outside, either reject or require explicit unassigned observation per approved policy. Never silently attribute it to another field.
- Weather: fetch by consented field/farm location (representative point), show forecast location and valid time, cache by suitable location key without exposing private farm geometries.
- Nearby mandis: use authoritative geocoded mandi points, source confidence/metadata, clear distance "straight-line" not route travel time.
- Marketplace proximity: buyer origin manual or consented device location; use farmer-provided public approximate listing location. No exact private farm polygon or home coordinate returned to buyer; radius results use same location semantics.
- A farm cannot infer soil pH/NPK from a polygon alone; do not auto-populate unknown soil inputs.
- Historical location and field revisions kept as appropriate; deletion/retention behavior documented.

## 8.4 GIS acceptance suite

- [ ] Create, view, edit, archive two farms/fields in actual PostGIS DB.
- [ ] Reject invalid, non-finite, self-intersecting, oversized, incorrect-coordinate or unsupported geometry.
- [ ] Known test fixture area within documented numerical tolerance; unit conversions consistent.
- [ ] Polygon edit recalculates area, updates revision and preserves relevant history.
- [ ] Point-on-boundary and outside-field observation behavior tested.
- [ ] Nearby fixtures within/outside radius, equal distance order, missing coordinates and pagination tested.
- [ ] GiST migration present; representative EXPLAIN evidence for relevant spatial query.
- [ ] Farmer-to-farmer unauthorized geometry/history and private-location leakage tests pass.
- [ ] Leaflet rendered in desktop + narrow mobile; draw/edit/cancel and accessible non-map controls work.

---

# 9. F05/F06 — Crop and fertilizer ML

## 9.1 M01 Crop Recommendation (preserve)

**Historical model:** Extra Trees v1.0.0, 22 classes, recorded macro-F1 0.996966 (~99.70%), reported 21/22 classes perfect on a development evaluation with Rice→Jute observed error. SHAP analysis cited potassium, humidity and rainfall as influential. These are historical dataset metrics, not validated field accuracy.

**Actual contract to inspect:** existing service on localhost:8001; main application endpoint recorded as `/api/v1/crop-recommendation`. Verify method and payload in current OpenAPI and artifact metadata. Typical inputs may include N/P/K, pH, rainfall, temperature and humidity, but use the exact actual input field names, units, supported ranges and preprocessing. Do not change model encoding or retrain without identified defect.

**User workflow:** farmer selects optional field, enters validated known values, sees units/help, requests recommendation, sees recommended crop, model output/context and actual available explanation, limitations and save/history. Use existing SHAP representation only as supported. A global SHAP feature-importance plot is not individual explanation; don't fabricate per-request contributions.

**Technical workflow:** API authenticates → validates field and exact model inputs → async HTTPX call to private model service with timeout → validates response → persists requested correct version/context → returns result. Error paths must not insert fabricated successful prediction. Model service validates artifact/checksum, loads once, exposes health/model information/readiness and prediction.

## 9.2 M02 Fertilizer Recommendation (preserve)

**Historical model:** Extra Trees with 200 estimators, random state 42; 4,513 records; 19 fertilizer classes; 9 raw input fields, 33 encoded features. Accuracy 0.954596 (~95.46%), macro-F1 0.971207 (~97.12%). Recorded artifact SHA-256:

```text
D4B13B0453A3949415948671CEA4E7D888A4FB8B47D8311A39F120C7DB542850
```

Verify actual artifact path and digest before using this as current evidence; don't regenerate/checksum-replace merely to make verification pass.

Historical main endpoint `POST /api/v1/fertilizer-recommendation`; inference service `/health`, `/model-info`, `/predict`; frontend farmer-only route `/fertilizer-recommendation`. Preserve exact 9-field contract, category vocabularies, encoder behavior and units. Model suggestion is not a dosage prescription; explain input-dependent limits, recommend appropriate local soil testing/advice for application specifics. Avoid dosage fabrication from class label.

**UX:** field selection optional, collect model-required inputs with known values (not inferred defaults), form validation, result + input summary + version, save to relevant history, clear handling for unknown crop/soil combinations. If no valid inputs, request user input rather than silently substituting invented values.

## 9.3 Cross-model prediction record and contract

Proposed shared metadata (adapt to actual schemas): prediction ID, owner, optional field/crop-cycle ID, type, input snapshot, timestamp, service model ID/version, artifact digest reference, result payload, confidence or scores only when supported and honestly defined, explanation metadata, limitation string, optional latency recorded server-side. History must not need to recompute results or rely on volatile model versions.

Shared failure rules:
- Input errors → stable 4xx with field-specific issues.
- Service not ready/timeouts/malformed response → explicit unavailable/failure status, no fabricated prediction.
- Model unavailable should not prevent marketplace, auth or farm map from functioning.
- Never expose stack traces, model filesystem paths or credentials to client.
- Use bounded request/retry budget; avoid blindly retrying non-idempotent persist operations.

## 9.4 Release gate for existing ML

- [ ] Artifact hashes/manifests, model info and input schemas verified; no unapproved retraining.
- [ ] Reproduce selected evaluation summary from saved artifacts/notebooks where practical; understand train/validation/test methodology.
- [ ] Unit and inference suites pass; expected input shape/categories, missing/unsupported input, malformed response, service timeout and readiness tests.
- [ ] Real backend-to-service calls produce correct outputs and history; ownership validated.
- [ ] User can submit both forms, view version/context and reopen a saved field-linked result.
- [ ] Benchmark latency under described hardware/environment; separate network vs model time, cold vs warm; report only measured quantities.

---

# 10. F07 — M03 Plant Disease Detection

## 10.1 Product requirements and limitations

Multi-crop visual screening from a leaf image. Farmer uploads an image (or camera capture if supported by browser), selects optional field/crop-cycle, submits and sees predicted crop/disease category, calibrated or clearly described model score, an optional top-k list, uncertainty and Grad-CAM heatmap where available. The result can become a geotagged field observation after review. No invented treatments, guaranteed diagnosis or "real farm accuracy" inferred from curated dataset tests.

Support healthy classes as distinct outcomes. Different diseases can share symptoms; unsupported crop varieties, multiple leaves, non-leaf images, poor lighting/blur, real-world backgrounds and distribution shift must be acknowledged. Grad-CAM illustrates influential regions, not biologically definitive disease localization.

## 10.2 Completed dataset baseline (recorded 16 Dec development)

| Item | Historical verified notebook output |
|---|---|
| Dataset | PlantVillage color, 54,305 original images, 38 classes across 14 crops |
| Raw integrity | all 54,305 matching SHA-256 inventory; all files verified; one RGBA image noted |
| Duplicate inspection | 21 exact duplicate groups; 310 perceptual candidates identified |
| Eligible manifest | 52,448 unique paths after quarantine/exclusions |
| Train | 36,715 |
| Validation | 7,873 |
| Test | 7,860 |
| Leakage check | all 38 classes in each split; no group/hash crossing reported |
| Tensor | 32 × 3 × 128 × 128, float32 inputs, int64 labels |
| Normalization | train-only RGB mean [0.4660, 0.4883, 0.4089]; std [0.1883, 0.1633, 0.2080] |
| Environment | CPU-first, approximately 15.4 GiB RAM, Intel Arc iGPU present; usable acceleration not confirmed |
| Baseline process | preprocessing notebook executed end-to-end without recorded notebook errors |

Quarantine was not uniform (e.g., recorded Soybean healthy 1,106 exclusions, Raspberry healthy 79); record impacts on class support. Keep raw files immutable, preserve manifest/version and exact split membership. Never casually shuffle or split the dataset again. Verify notebook and manifests in repo before training. Do not count quarantined/duplicate samples as training or test samples. Confirm dataset and pretrained-weight license before redistribution.

## 10.3 Consolidated notebook sequence (Codex + Meghna)

**One new M03 notebook only** (suggested name: `M03_Disease_Training_Evaluation_Export.ipynb`). ML03.0–ML03.5 below are sections/checkpoints inside that notebook, not six notebooks. Reuse the already completed preprocessing output and DataLoaders; only re-run integrity checks and load the manifest. Use checkpoint/restart cells to avoid retraining on every execution. ML03.6–ML03.7 are ordinary inference-service/platform code and tests, not notebooks. Run a compute pilot, compare a single practical transfer candidate if baseline/CPU budget permits, and avoid expensive grid searches or repeating EDA.

### ML03.0 — Reconcile and freeze data
- Read prior notebooks/artifacts and manifest; rerun shape/class/hash/group guards as required.
- Confirm seed, preprocessing, class-id mapping, split sizes, environment versions, RAM and disk free.
- Record baseline only; no new preprocessing unless concrete defect.
- Save reproducible configuration alongside results.

### ML03.1 — Custom CNN baseline
- Design small CNN with stacked convolution, activation, normalization as appropriate, spatial reduction, dropout/regularization if justified, and 38-logit head.
- Establish parameter count, input/output shape, loss (multiclass cross-entropy), optimizer, LR, epoch budget, batch-size and seed. Use train/validation partitions only during development.
- Sanity checks: one forward pass, finite loss, small-batch overfit and gradients; no accidental CPU/iGPU/memory assumption.
- CPU time-boxed pilot, estimate seconds/epoch and choose feasible training budget before full run.
- Log train/val loss and accuracy/macro F1, class supports; checkpoint best by a predeclared validation metric. Record epoch/time/hardware, not invented performance.
- Save optimizer state for reproducible restart; keep artifact outputs separate from raw data.

### ML03.2 — Improvement and transfer learning
- Inspect baseline errors and imbalance; use train-only augmentation (reasonable rotations/brightness/crop/flip where disease semantics remain valid), class weighting only if justified by observed support.
- Compare practical lightweight pretrained option (e.g., MobileNet) under same split; ResNet/EfficientNet candidates if CPU/time allows. Use proper transform/normalization for pretrained architecture, record changes; validate inference parity.
- Frozen-backbone head training before optional limited fine-tuning; avoid multiple heavyweight full training runs simply for resume.
- Compare validation macro F1, per-class recall, model size, CPU latency, training time and failure cases.
- Pick best deployable model based on validation + compute footprint, not single highest headline accuracy.

### ML03.3 — Final evaluation and uncertainty
- Freeze selected configuration, weights and threshold before test evaluation; test split remains untouched for selection.
- Report overall accuracy, macro/weighted F1, macro precision/recall, per-class precision/recall/F1/support, confusion matrix, calibration/score interpretation, inference footprint and throughput.
- Include clear failure examples. Softmax score is not necessarily calibrated probability. If confidence threshold used, choose on validation and document coverage/precision tradeoff; report test behavior separately.
- Attempt a separately labeled small meaningful external/field-image set if possible. Include unsupported/non-leaf/blurred examples to test warning behavior. If none available, explicitly limit claims to PlantVillage test distribution.
- No tuning on test after viewing results; if flaws force retraining, document evaluation protocol and avoid presenting reused test as pristine.

### ML03.4 — Grad-CAM
- Choose final convolution feature map and class; verify gradients and spatial mapping; upsample and overlay on original/preprocessed image consistently.
- Generate representative healthy/disease/correct/incorrect examples; sanity-check heatmaps align with the actual input and emitted prediction.
- Handle missing gradient/constant activation/invalid heatmap safely; explain unavailable rather than fabricated heatmap.
- Heatmap generation may be opt-in or bounded separately if CPU costly. Don't claim heatmap marks exact lesion boundary.

### ML03.5 — Artifact packaging
- Freeze architecture/config, `state_dict` and class-id/name mapping, image transform, normalization, resize semantics, confidence policy, version, dependency versions, SHA-256, eval manifest and limitations. Do not load untrusted serialized files.
- Independent artifact verification, startup loader checks shape/key consistency, smoke prediction, deterministic preprocessing parity.
- Keep raw dataset out of product runtime/container and Git history; store approved artifacts in reproducible, size-controlled distribution path.
- Document training reproduction, source/rights, supported classes, performance and data limitations in model card.

### ML03.6 — Standalone inference service
- FastAPI with health/readiness/model-info/predict; exact endpoint names follow existing service conventions.
- Accept bounded image payload; decode actual format, enforce pixel limit, RGB conversion, resize/normalize identical to selected model. Reject unsupported, malformed or oversized images and decompression risk.
- Load model once in eval mode, inference mode for ordinary prediction, use necessary gradient context only for Grad-CAM.
- Return version, predicted class ID/name, crop, healthy/disease category, score interpretation, top-k if supported, uncertainty status/errors, explanation reference if generated.
- Bound concurrent CPU inference, use timeouts; fail readiness if artifact invalid. Avoid storing original images by default in the model service.
- Tests: artifact verification, input size/type, RGB/RGBA handling, deterministic shape/probability range, class mapping, low-confidence path, corrupted image, service unavailable, Grad-CAM shape/range.

### ML03.7 — Main backend integration + field observation
- Claude can prepare platform schema, upload UI and adapter contract concurrently, but only with clearly labeled development stubs/mocks in test environment. Never expose placeholder predictions as product.
- Main API validates user and optional field, reuses secure upload pipeline or transient bounded image forwarding, calls service via private network.
- Store prediction metadata; user-confirmed saved observation may persist authorized image/heatmap references and geolocation; apply retention and cleanup rules. Use original source metadata and observation timestamp.
- Build field timeline and map marker with prediction context; support unassigned observation if approved. Protect private media access.
- Explicit out-of-distribution warning/retake guidance; no disease-specific chemical prescription from model class alone.
- End-to-end: upload real held-out image → successful model inference → actual result display → optional save → reopen field history and marker; test unauthorized access and model unavailable.

## 10.4 ML execution decision gates

| Gate | Required evidence | If not passed |
|---|---|---|
| D0 Data | manifest, no split/group leakage, frozen preprocess | repair documented defect before training |
| D1 Baseline | completed CPU pilot + training/eval history | reduce compute scope or adjust achievable timeline |
| D2 Selection | validation comparison and justified deployable model | choose baseline if quality sufficient; no claim of full model comparison if not run |
| D3 Test | held-out results, errors, limits, score policy | block public prediction or label experimental appropriately |
| D4 Package | artifact digest, parity, safe image handling | no production service |
| D5 Integration | real UI/API/DB and geotag acceptance | feature incomplete, don't present placeholders |

**Important:** quality and generalization targets are to be set and documented after validation baseline, before final test. Do not predeclare 99% or force a target result. CPU training is a critical schedule risk. The same no-fabrication and holdout discipline applies to M04–M06.

## 10.5 — F24 / M04 Crop Yield Prediction (mandatory)

### Problem and product contract

Estimate crop yield for the supported crop, season and region/granularity of the training data. The output is an estimate with units, reference period, model version, coverage, provenance and limitations. For a dataset measured at district/state level, describe the result as a regional estimate, not a proven yield prediction for an individual farm. Optional total production estimate is mathematical yield × user-confirmed mapped/harvested area with consistent units; never confuse predicted production with measured harvest. Farmer selects field/crop cycle, enters only supported known values, receives prediction, sees context and can save a record. No guaranteed yields.

### Data and notebook

Suggested new notebook: `M04_Yield_EndToEnd.ipynb`. Candidate data sources for R00 review are authorized crop production/area/yield datasets from official agricultural statistics or a documented licensed dataset, with geographic identifiers, crop, season, year and valid units. These are candidate types, not verified downloads or preapproved providers. Verify the uploaded/repository dataset first; do not silently substitute synthetic labels. If joining weather/soil data, use only information available at prediction time, match location/period and record coverage; no zero-fill or invented measurement.

Single notebook sections:
1. Configuration and source manifest: dataset identifier, license, schema, target/granularity, source date, checksum, feature availability at inference, unit conversion and split policy.
2. Audit/clean: missing values/categories, duplicates, impossible units and values, crop/region/season coverage, target calculation only where approved. Prevent label leakage: if target yield is production divided by area, production is not a prediction-time input; predicted-period realized statistics are excluded. Keep correlated crop/region/year groups together appropriately.
3. Frozen train/validation/test: chronological holdout for future seasons, geographic or group holdout if claiming transfer; report each design's scope. Fit preprocessing on train only; unseen categories safely handled.
4. Baseline: historical median/mean conditional on available crop/region/season; compact regularized regression or tree baseline, compare one CPU-friendly ensemble (Extra Trees/Random Forest/HistGradientBoosting as appropriate). Small justified settings only, not exhaustive grids.
5. Validation selection then once-only held-out evaluation: MAE, RMSE, R² where meaningful, error by crop/region/season/support, bias and baseline comparison. If prediction intervals are provided, derive/calibrate with validation only and measure coverage and width on holdout. Do not invent intervals from arbitrary percent. Mark unsupported combinations and out-of-range inputs.
6. Explainable behavior: permutation importance/SHAP if feasible, known limitations and error examples. Export fitted preprocessing+estimator, schema/version, evaluation metrics, coverage metadata, hash/model card and real sample prediction. Save reusable helpers in source, not notebook-only runtime dependencies.

### Inference and integration

Proposed logical model-specific DTO (adapt verified dataset and actual API): crop, region/season/year, approved pre-season or in-season features with units; optional field/crop-cycle ID validated by main API, not necessarily sent to model; response yield estimate and unit, prediction period, scope level, interval if validated, version, warning/status, provenance. No realized end-of-season features or invented NPK from GIS. Model route rejects unsupported combinations rather than stale/hallucinated default values. Main backend owns persistence, authorization and history; UI displays scope, estimate context, actual units and exportable/saved history.

Acceptance:
- [ ] Actual approved dataset and target definition; documented available-at-prediction features and leakage checks.
- [ ] Held-out comparison to meaningful simple baseline, support/error/coverage and documented model limits.
- [ ] Reproducible artifact + hash, model card, inference smoke and unsupported-input regression tests.
- [ ] Farmer can request a real estimate using valid input, see regional versus field scope and save/reopen result; cross-owner and unavailable-service tests pass.
- [ ] No unsupported field accuracy, production total or monetary guarantee.

## 10.6 — F24 / M05 Irrigation Intelligence (mandatory)

### Problem and product contract

Provide context-aware irrigation decision support from defensible measured soil/water/weather/crop-stage observations. Determine supported learning target at R00, e.g. an observed irrigation-needed class or measured soil-moisture/irrigation outcome when valid labels exist. Never train a model on arbitrary invented labels and present it as agronomically validated. If labels are derived from a documented agronomic rule rather than independently observed, report that limitation explicitly; a deterministic rule engine alone is not a trained M05 model. This module is not automatic water/pump control, dosage advice or a guarantee.

User selects field/crop-cycle and enters actual soil-moisture readings (with unit/measurement depth when available), crop/stage, recent/forecast weather and irrigation context only when supported by the dataset. Result communicates a screening class/estimate, input timestamp, scope, uncertainty, warnings, and an appropriate next step such as checking moisture/professional guidance; no precise water amount without independently validated data, units and domain support.

### Data and notebook

Suggested new notebook: `M05_Irrigation_EndToEnd.ipynb`. Candidate source is an authorized agricultural irrigation or soil-moisture observation dataset with explicit target, sampling time, measurement units, context and license; prioritize actual observed labels/measurements. Verify the real dataset in R00. Do not conflate sensor raw units, percentages and volumetric moisture; do not infer readings from polygon, location, crop choice or a weather forecast alone.

Single notebook sections:
1. Source/label manifest, target rationale, units, known prediction-time feature schema, class coverage or target support, agronomic/sensor limitations.
2. Audit missing/sensor-invalid values, contradictory observations, duplicates, group/site/device/crop IDs, timestamps, intervention timing, missing metadata; remove post-decision measurements or proxy leakage. Ensure features truly available from form/approved provider.
3. Grouped/chronological train-validation-test split appropriate to sensor/site/time/crop structure; fit preprocessing on train only. Random split of near-identical sensor readings is not proof of farm generalization.
4. Meaningful baseline (majority/threshold/season baseline as appropriate) and one/two CPU-friendly supervised models; e.g. regularized logistic regression and Extra Trees/Random Forest classifier for valid class labels, or baseline/compact tree regressor for a measured continuous target. Use class weights only if justified. Keep algorithm choice dependent on actual label.
5. Validate with confusion matrix, macro F1, precision/recall for irrigation-needed and not-needed, calibration/coverage if scoring; explicitly report false-negative and false-positive risks. For regression report MAE/RMSE/bias and validated intervals where feasible. Evaluate by site/time/crop where data permits. Set abstain/uncertainty and support thresholds using validation, not test.
6. Explain feature effects/importance where practical, document limits and agronomic guard rules separately from model, export pipeline/config/schema, eval report, checksum, model card and sample predictions. Never imply classifier score equals water requirement.

### Inference and integration

Proposed DTO: field/crop metadata and model-supported measured/known features with units/timestamps; response target class/estimate, score only with explained meaning, uncertainty/warnings, model version, source scope and suggested verification step. Server validates plausible bounds, stale/missing features, unsupported crop/stage conditions; does not substitute fabricated values. Keep ML output and transparent rule-based safeguards separate. Store actual result with field and input snapshot, allow a user-recorded irrigation activity without claiming predicted recommendation was executed.

Acceptance:
- [ ] Real authorized labeled/measurement dataset with defensible target, known input units and availability.
- [ ] Leakage-safe site/time grouped evaluation and baseline comparison; documented asymmetric error and abstention policy.
- [ ] Artifact, real service and regression tests; stale/missing/unsupported inputs fail safely.
- [ ] Actual field-linked result and history with limitations and no unsafe/unvalidated exact water prescription.
- [ ] If adequate label data cannot be obtained, immediately report M05 blocked; do not quietly substitute rules or fake data and call the ML requirement complete.

## 10.7 — F24 / M06 Mandi Price Forecasting (mandatory)

### Problem and product contract

Forecast the future modal or another approved consistently defined commodity-market price series for a defined horizon and cadence (daily or weekly depending on real data). Display observation dates, actual historical series, forecast issue date/cutoff, forecast dates, unit/currency, exact market/commodity/variety, model version and uncertainty where evaluated. A historical forecast is distinct from a live observed price; no guaranteed price, revenue or trading advice. For sparse unsupported series, show insufficient data. Prefer a narrow defensible set of well-supported series rather than meaningless nationwide coverage.

### Data and notebook

Suggested new notebook: `M06_Mandi_Price_Forecast_EndToEnd.ipynb`. Candidate data: approved historical mandi price records (authorized official market statistics/public datasets where available and rights verified), existing repository/import data only if provenance and quality are established. R05 owns normalized production source/market identifiers and historical ingestion; M06 can train from the same approved offline snapshot in parallel and records the exact snapshot/version/cutoff.

Single notebook sections:
1. Source snapshot and schema: market ID/commodity/variety/date/unit/currency/target; dedupe key, historical cutoff, reporting cadence, missing-day and correction policy. Never mix units or market series or use demo data as real history.
2. Audit and prepare series: sort by date, handle missing days/irregular frequency clearly; no interpolation across evaluation boundary or using future data. Establish minimum history/coverage and choose horizon/cadence supported by evidence.
3. Chronological train/validation/test and rolling-origin backtest with expanding/sliding training windows, horizon-aware gaps if needed. Never use random row split. Feature lags and rolling aggregates shifted to exclude target/future; calendar features available in advance; only actual time-known external inputs. Fit transforms on training window.
4. Compare naive last-value and seasonal-naive where supported; one lightweight forecasting alternative (e.g., lagged tree regressor; optionally simple exponential smoothing/ARIMA if justified by stable cadence and compute). For multistep prediction define direct or recursive policy and never feed actual future values at test time. No unnecessary neural network/Python dependency or large model search.
5. Evaluate holdout and rolling folds with MAE/RMSE, scaled error (e.g. MASE when denominator meaningful), horizon-wise errors and directional performance only if defined. Use actual baseline comparison; explain sparse series and regime shifts. If intervals offered, calibrate from validation residuals with documented method, report empirical coverage/width on holdout; omit rather than invent an interval.
6. Export model and series metadata, exact lag requirements, data cutoff/horizon/frequency, feature-pipeline version, validation metrics, checksum/model card and realistic sample inference. Track stale artifact/input data; refresh/retrain only via an explicit offline job after sufficient newly observed data, never automatic training in request path.

### Inference and integration

Proposed DTO: approved market/commodity/variety/unit series identifier, forecast request horizon restricted to validated support, last observed cutoff/history supplied by backend or a checked snapshot. Model service verifies contiguous/sufficient available history according to defined missingness policy, series support, artifact metadata and date semantics. Output dated forecast estimates and units, uncertainty if validated, cutoff/source/version/warnings; history chart visually separates observations and forecast. Mandi location and proximity do not imply forecast availability. Persist forecast metadata/snapshot for reproducibility; show stale/insufficient data explicitly. No look-ahead in live or backtest mode.

Acceptance:
- [ ] Approved real, dated, unit-consistent source data with verified historical coverage.
- [ ] Chronological holdout/rolling backtest, naive benchmark, leakage checks and documented horizon-specific errors.
- [ ] Reproducible artifact and real inference on eligible series, with missing/unsupported/stale-series tests.
- [ ] Mandi UI identifies source/date, cutoff, forecast horizon, observed vs forecast values and limitation/uncertainty; real API and persisted forecast context.
- [ ] No forecast presented as current mandi price, revenue, or guaranteed result.

## 10.8 — Cross-module minimum viable ML workflow and notebook count

**Owner-confirmed priority:** six trained task modules, not six disconnected toy demos. Use four new consolidated notebooks at most. Preserve M01/M02 complete notebooks and M03 preparation; if an existing notebook can be safely extended rather than create a new one, fewer is fine.

| New notebook | Sections (one runnable notebook per pending task) | Artifact and service exit |
|---|---|---|
| M03_Disease_Training_Evaluation_Export.ipynb | load prepared data → checks → CNN pilot/baseline → one feasible comparison → validation selection → frozen final evaluation → Grad-CAM → export | weights, class mapping, transforms, model card, tested prediction |
| M04_Yield_EndToEnd.ipynb | source/clean → leakage-safe split → baseline + compact ensemble → held-out regression → explainability → export | pipeline, scope/unit schema, support checks, card, tested prediction |
| M05_Irrigation_EndToEnd.ipynb | source/label audit → grouped/time split → baseline + compact supervised model → error/guardrail evaluation → export | pipeline, label/units/threshold metadata, card, tested decision support |
| M06_Mandi_Price_Forecast_EndToEnd.ipynb | source/series audit → cutoff and lags → naive + lightweight comparison → rolling backtest/final holdout → report/export | forecast artifact and series/horizon contract, card, tested forecast |

Notebook execution rules:
- One notebook per task, section headers and clear cells, single configuration cell, reproducible seed, paths relative to repo, train/validation/test manifests, deterministic report output, restartable checkpoints. No repeated EDA notebooks or theory-only phases.
- Codex generates code; Meghna executes locally, shares actual output; review at dataset/label and validation/selection checkpoints only, not a new notebook every decision. Final test is reserved until model and thresholds frozen.
- Run lightweight M04–M06 baselines using CPU-friendly datasets/models while M03 trains only if resource measurements permit; avoid multiple processes consuming all RAM. Timebox architecture comparisons, optimization and plots; use a qualified baseline if stronger model does not improve practical quality.
- Factor shared dataset checks, artifact hashing, evaluation report and serving helpers into normal Python modules where useful. Service code, API contract tests, migrations and frontend are not notebooks; no notebook execution in deployment.
- Quality gates are non-negotiable despite compression: actual usable data, defensible target, leakage-safe evaluation, baseline, model card, artifact, real inference and end-to-end UI. No new unneeded training for M01/M02 and no pretending a rule is a fitted predictor.
- At R00 verify source/label availability for M04–M06 immediately. If any model blocked, identify precise blocker, owner action and recovery choice. Do not continue until late deadline then drop the model. Prefer simpler, narrower, honest supported scope to an unvalidated broad model.

#### A0–A4 acceptance gates for each M04, M05 and M06 (not additional notebooks)

| Gate | Required evidence |
|---|---|
| A0 Data | approved real dataset, license, provenance, defensible target/unit, inputs known at inference, coverage, frozen leakage-safe split |
| A1 Baseline | meaningful train-only simple baseline and compact candidate; actual validation evidence and resource measurement |
| A2 Selection | validation-based model choice, scope and confidence/interval policy frozen before test; no unsupported cases |
| A3 Evaluation/package | final holdout or backtest, limitations, exact pipeline/feature contract, artifact checksum and model card |
| A4 Serving | startup verification, actual inference, valid/invalid/unsupported/stale/unavailable tests; ready for R08 and G3 |

### Six-model release evidence tracker (update with actual evidence)

| ID | Dataset/source and split | Model artifact / version | Eval evidence | Service tests | End-to-end local | Production smoke |
|---|---|---|---|---|---|---|
| M01 | historical evidence; verify | existing; verify | historical macro-F1; verify | rerun | pending confirmation | pending |
| M02 | historical evidence; verify | existing; verify | historical metrics; verify | rerun | pending confirmation | pending |
| M03 | preprocessing complete; verify manifest | pending | pending | pending | pending | pending |
| M04 | source/target selection pending | pending | pending | pending | pending | pending |
| M05 | valid source/labels pending | pending | pending | pending | pending | pending |
| M06 | verified historical series pending | pending | pending | pending | pending | pending |

Only when all six rows have current evidence (and all platform gates pass) is the full six-model release eligible for G4/G5. The table is not a commitment that data/compute feasibility is already established.

---

# 11. F08 — Weather intelligence

## 11.1 Product scope

- Current conditions and multi-day forecast where approved provider supplies reliable data.
- Context selection: saved field/farm, optional manually selected location, device consent; display location and valid time.
- Temperature, humidity, precipitation/rain probability, wind and other explicitly available fields with units. Avoid unsupported values or misleading conversion.
- Farm advisory cards derived from transparent, documented thresholds/rules on available forecast data (e.g., potential rainfall affecting outdoor work). These are informational, not automated irrigation/pesticide dosage instructions.
- Recent weather source status, coverage, last successful fetch and stale warning.
- Weather unavailable/disabled must not block other platform features.
- Weather history, richer evapotranspiration/irrigation calculations and extreme weather alerts are expansion areas. M04 yield and M05 irrigation are mandatory independent model modules in §10.5–10.7; weather data may be an explicitly timestamped feature only if the deployed model was trained/validated with compatible units and availability.

## 11.2 Implementation

Existing weather provider adapter, bounded cache/stale policy and owner-scoped route were reported; `WEATHER_PROVIDER` previously defaulted to disabled. Inspect `weather_provider.py`, `weather_service.py`, weather router/schema and frontend. Provider selection is gated by current terms, access, commercial/student usage, quota, attribution and data retention. Open-Meteo was historically mentioned, but no license/production selection is asserted here.

- Server-side normalized DTOs and location input validation, explicit units/timezone/forecast timestamp.
- Cache using normalized location + request variables, freshness policy and bounded TTL/size; mark stale data explicitly. No fake "live" fallback.
- Short timeout, bounded retry on transient failures, provider quota and error category; no endless retry or per-render provider storm.
- No provider secret embedded in React bundle. Avoid sharing precise private coordinates beyond the minimum required/consented use.
- If unavailable, show last available authorized timestamped snapshot if policy allows, or clear unavailable state.
- Rule outputs need source measurements and valid time; no inference that current conditions equal field-specific sensor measurements.

Acceptance: [ ] provider rights/config recorded; [ ] real controlled request succeeds where enabled; [ ] unit conversion/forecast date checked; [ ] field owner check and manual location; [ ] disabled/error/stale/timeout/quota/cache tests; [ ] UI accurately labels source and timestamp.

# 12. F09/F10 — Mandi price and market intelligence

## 12.1 User-facing capability

- Search/filter by commodity, variety where available, state/district/market, reporting date and unit.
- Display minimum, maximum and modal price when source supplies them; preserve currency/unit and observation date, not simply fetch date.
- Historical trend for comparable commodity + market + variety + unit; no trend chart mixing incompatible series; handle gaps and duplicates.
- Compare nearby mandis with clearly labeled straight-line distance and actual dated records.
- Link market source and confidence/coverage; show historical records if licensed, date and mode plainly labeled. No seeded demo record may masquerade as actual current price.

## 12.2 Ingestion and data governance

Historical frontend/backend query/history and explicit demo seeds existed. Must add or verify a traceable source/import pipeline. Candidate approach: owner-selected authorized public government/market dataset or properly licensed downloadable/API source, e.g., a suitable official mandi price dataset; current terms, tokens, availability, coordinates and schema to be verified before enabling. No scraping prohibited/private sources or assuming provider availability.

- Stage source file/response with source ID, retrieval timestamp, observation date, license/attribution, schema/version and hash as practical.
- Normalize commodity/market identifiers and price values by documented mapping; unknown names retained as source values or rejected deliberately, not guessed.
- Require nonnegative comparable price ranges and min ≤ modal ≤ max when source schema warrants. Missing price represented as null/unavailable, not zero.
- Idempotent dedupe/upsert key (source, market identifier, commodity, variety, observation date, unit; include grade if needed). Use unique constraints and correction handling/provenance logs. Do not overwrite different units.
- Job: validate, quarantine invalid rows with reason, transactionally import, record rows accepted/rejected, source status, latest observation, last success/failure.
- If source allows scheduled updates, use explicit command/scheduler with safe retries and lock/idempotency; no runtime startup import or hidden automatic mutation.
- Store nullable, independently sourced market location point; geocoding confidence and source reference, avoid misleading city-centroid precision. Distance unavailable for unlocated markets.
- Demo/test records isolated to test DB or explicitly marked; public release queries exclude them by default.
- Freshness rule documented per source and dataset cadence; never insinuate a market is live when last observation is old.

Acceptance: [ ] source/license approved; [ ] reproducible import sample with real dated provenance; [ ] idempotent reimport/no duplicates; [ ] malformed/negative/inconsistent units rejected; [ ] price query/filter/history correctness; [ ] nearby spatial query; [ ] stale/no-data/source failure UI; [ ] no fabricated live values.

---

# 13. F11–F16 — Crop exchange and buyer workspace

## 13.1 Marketplace listings

Existing listing browse, filtering, owner management, images, status change and frontend screens provide foundation. Audit current lifecycle/status vocabulary before writing migrations. Extend minimally.

**Listing fields:** owner/farmer ID, category/commodity, title/description, variety and quality/grade if actually provided, available quantity + unit, asking price + currency/per-unit basis (or explicitly negotiable), availability/harvest date, permitted public locality and optional coarse geospatial point, images, status, version/timestamps. Optional field/crop-cycle link is private unless explicitly consented for public display; never use listing as access path to private farm records.

Proposed lifecycle mapped to existing enums: draft → active/published → paused/closed/sold-out → archived; transitions explicitly enforced. Remove invalid publication; public browse only eligible active rows. Clarify whether closed listings can be reactivated and whether quantities may be changed with accepted requests. Race-safe updates where concurrent actions matter; use optimistic version or transaction policy.

- Farmer creates draft, previews and publishes valid complete listing. Edit own data, pause/archive with confirmation, manage images.
- Buyer (and visitor if policy permits) browses cards, detail and search. Search by commodity/category, textual locality, price/quantity ranges and unit, dates, distances; sort by newest/price/distance with stable secondary ordering. Validated query bounds and pagination. Do not use numeric combined price comparisons across units without normalization.
- Search should use existing query/index approach until measured need for full-text index; never concatenate untrusted SQL.
- Listing details communicate asking price not a verified market value; display source "Farmer provided" for quality claims.

## 13.2 Images and storage

Current bounded image processing utilities were reported: MIME/decoded format, dimension limits, re-encode, random filename and atomic publication. Preserve and verify. Browser validates for UX only. Server enforces file bytes/size, decompression limits, decoded image format, metadata stripping, ownership, quota and safe file path; prohibit arbitrary uploaded SVG/HTML/executable files.

Public listing media and private disease/field images have different access requirements. Do not reuse public static upload serving for private observations. Persist file metadata/storage key, content type, size, owner/purpose, lifecycle; never rely on client path. Delete orphaned/temp files safely after failed DB transaction, replacement or archival per retention rules; do not delete shared asset references. In cloud, use persistent storage, not ephemeral service disk for permanent files.

## 13.3 Genuine transaction intent flow (recommended December core)

Minimum viable exchange is a **persisted purchase inquiry/request**, not simulated checkout. Buyer provides desired quantity/unit, proposed price only if negotiation supported, message or pickup timeframe if agreed; server links to active listing and permitted buyer. Farmer sees request and can explicitly respond/decline. Buyer can withdraw/cancel according to state. Both see consistent timeline/notifications.

Suggested inquiry states (adapt existing if present):
- `pending`: created, no inventory promised.
- `responded` or `declined`: farmer action recorded.
- `withdrawn`: buyer withdraws pending request.
- `closed`: parties conclude inquiry; does not prove money exchanged.
- Requests on archived/hidden listing: do not allow new; maintain existing history according to policy.

For R1 MUST inquiry flow, no automatic stock decrement or sale claim. Distinguish "Buyer's requested quantity" from "available inventory"; validate against current availability policy. Use idempotency token/request key on retry; invariant: buyer cannot request own listing; only request participants and relevant admin under policy may see it.

## 13.4 Optional R1 TARGET accepted order / stock reservation

Only implement after owner confirms business semantics. Proposed order states: requested → accepted/reserved → fulfilled or cancelled/expired; decline from requested. Define actor, allowed transition, timestamp/reason and reservation behavior for every state. Accepted quantity reserves available stock in a database transaction (row lock or atomic conditional update); prevent oversell across simultaneous accepts; cancellation releases once, fulfillment finalizes once. Immutable price/quantity snapshots; user sees no implied payment.

- No real charges, refunds or escrow in December unless separately approved and implemented through compliant integration.
- Fulfillment marked by agreed actors; evidence and disputes in future scope.
- If ratings added, restrict to eligible completed exchange, one review per appropriate party/transaction, prevent self-review and moderation.
- Do not call requested/offered value revenue. Confirmed completed quantity/amount only where genuinely recorded by approved semantics.

## 13.5 Buyer dashboard

Saved searches/favorites (TARGET; owner-scoped), recent inquiries, pending responses, conversation unread state, contextual market information, browse quick action. Persist favorites if delivered; otherwise omit button. Display actual quantities per unit and real request states.

## 13.6 Acceptance

- [ ] Farmer create/edit draft, upload valid image, publish, pause and archive; other user cannot mutate.
- [ ] Public view excludes drafts, paused/hidden/archived records as contract defines.
- [ ] Search/filter/sort/pagination validated and deterministic; near-search returns appropriate public location/distance.
- [ ] Buyer creates request, farmer responds, buyer withdraws/can see status; persists across reload.
- [ ] Cross-owner, wrong role, self-request, hidden listing, invalid units/quantities, duplicate network retry tested.
- [ ] If reservation implemented: simultaneous accept cannot oversell; exact once release/finalize; transaction rollback tested.
- [ ] Storage limits, corruption, wrong role, orphan cleanup and private-media isolation tested.

# 14. F13 — Communication, notification and reporting

## 14.1 Messaging

Existing source reportedly stages `message.received` notification in same DB transaction, uses cursor pagination and batched summaries. Verify actual persistence/transaction semantics. Buyer/seller conversations driven by marketplace/inquiry context, with participants authorized from record, not arbitrary user identifiers from browser.

- Send text message with input length/content validation; do not allow rich untrusted HTML.
- Thread list with last message and accurate unread count, ordered by time + ID. Cursor stable under new messages.
- Conversation messages paginated; authorized participants may read only relevant conversation. Read acknowledgement idempotent and scoped.
- Polling is acceptable for December; use bounded interval, stop when screen inactive/unmounted, retry/backoff on failure, avoid duplicate message rendering. WebSockets only if existing verified need.
- Generic "send message" without listing context must follow existing anti-abuse policy; no unsolicited contact scraping.
- Reporting/spam controls and blocking (TARGET) with moderation workflow; do not promise full abuse prevention.

## 14.2 Notifications

In-app notifications for message received, buyer request created/responded/withdrawn, meaningful listing/admin events, optional verified weather alerts. Each has recipient, typed event, safe related object ID, created/read timestamp. Link only if user still permitted; rendering gracefully handles archived/deleted referenced object.

- Persist event atomically with domain change where required, or use documented idempotent outbox approach only if asynchronous delivery is needed.
- Paginated read/unread list, mark one/all read idempotently, unread totals stay synchronized on polling.
- Notification preferences, external email/push/SMS delivery, retry queue and retention are TARGET/R2 depending on scope; don't show toggles for nonexistent channels.
- No duplicate in-app notification on idempotent retry; test atomic rollback.

Acceptance: [ ] two accounts exchange messages and see actual unread counts; [ ] blocked/unauthorized recipient and thread ID rejected; [ ] message/notification transaction rollback; [ ] pagination under new messages; [ ] read-state sync persists; [ ] bounded polling and responsive UI; [ ] link permissions enforced.

# 15. F17–F20 — Knowledge Hub, analytics and administration

## 15.1 Agricultural Knowledge Hub / RAG

**Product requirement:** farmers can search curated agricultural guidance and obtain source-backed responses linked to relevant crops, disease symptoms, stages and regional context. Platform should provide trustworthy information, not open-domain agentic actions. Retrieval-first architecture is practical when local generation is too expensive.

### Corpus and ingestion (mandatory before calling it RAG)
- Select approved, license-compatible agricultural extension manuals, fact sheets, government/university material, and model limitation docs as appropriate; record source title, publisher, URL/identifier, date, region, crop/topic, license, version and page/section.
- Do not ingest private farm data or unlicensed copyrighted document collections without permission.
- Parse document sections, preserve headings/provenance, normalize clean text, remove duplicated boilerplate, chunk with measured size/overlap and stable chunk IDs.
- Corpus version, source hashes, embedding model/version and index manifest; validate deterministic incremental upsert/rebuild.
- Create curated questions with expected supporting source passages and unanswerable/adversarial cases; benchmark retrieval recall@k, precision/relevance, latency and citation validity. Do not invent benchmark metrics.

### Retrieval and generation design
1. Query validation and language/topic context; optionally selected field/crop metadata only with owner authorization and consent.
2. Retrieval: start with lexical/BM25 or existing database search; add compact local sentence embeddings and vector search if compute/accuracy justify. Optional hybrid rank fusion/reranker, compare against baseline. Choose PostgreSQL vector extension/FAISS/local index or existing approved component based on constraints; no arbitrary additional DB.
3. Return top relevant passages with source and sections. Enforce bounded context and deduplication; fail closed when unsupported.
4. If local/self-hosted generation runtime is viable, generate concise grounded response from retrieved evidence, validate citations refer to actual retrieved passages, separate facts/uncertainty. No OpenAI/Gemini core dependency. LangChain acceptable only if it provides clear orchestration benefit.
5. If no viable model/runtime, ship **cited knowledge search**, accurately labeled (not a generative RAG assistant); UI can show source snippets/links. Never generate mock answer.
6. No speculative pesticide dosages or contradictory health advice; when evidence insufficient or recommendation high-impact, state limit and refer to verified local expert/official guidance.
7. Source content is untrusted; retrieved text cannot override system/business rules or trigger tool calls. Do not allow retrieved content to expose other users' data or access external services automatically.

### Knowledge UI and acceptance
- Search by query/crop/topic; source cards with date and applicable region; answer citations adjacent to claims; helpful insufficient-evidence state.
- Disease result may offer related curated sources, not a generated treatment presented as model output.
- [ ] Approved source and license/provenance manifest.
- [ ] Reproducible indexing and source/version mapping.
- [ ] Real held-out question evaluation and citation checks; actual latency documented.
- [ ] No-source, conflicting evidence, unsafe or irrelevant queries handled.
- [ ] Source updates, unavailable embedding/runtime and private-data boundary tested.
- [ ] Public deployment labels exact delivered capability: cited retrieval or evidence-grounded generative RAG.

## 15.2 Analytics and dashboard semantics

Analytics are derived from actual owner-scoped DB data; build from explicit definitions, not UI counters.

| Metric | Definition |
|---|---|
| Farms / fields | active authorized objects (separate archived count where useful) |
| Mapped area | sum of mapped field areas with units; if fields overlap, distinguish sum from union area |
| Crop-cycle count | by explicit state/date, not inferred from latest prediction |
| Predictions | persisted successful results by model and date; attempts/errors separately if measured |
| Disease observations | user-saved records by field and category, not number of confirmed diseased plants |
| Listing statuses | count of listing IDs per authoritative state |
| Active quantities | grouped by commodity and unit, no incompatible-unit sum |
| Inquiries | distinct request IDs by actual states |
| Fulfilled quantities/value | only when supported by verified fulfillment/price policy; not payment receipts |
| Market trends | dated comparable source records, no invented interpolation or current claim |
| Buyer activity | own saved/request/conversation events, not private seller details |

Add date range (and field filter for farmer) with bounded queries, explicit date timezone, loading/error/empty states, dashboard drill-through. Show a number only if data behind it exists. Chart axes/units, text fallback and mobile readability. SQL aggregates must be tested on known fixtures and owner-separated users. No cross-role leakage through totals.

## 15.3 Admin and governance

Minimum secure foundation: existing `RequireAdmin` guard (historical) and no public role promotion. Proposed R1 TARGET admin UI includes:
- Read high-level real operational counts, provider freshness and model readiness.
- Search users and review permitted public listing metadata; hide/restore a reported listing with reason.
- Suspend/reactivate user with reason, revoke sessions according to auth policy; prohibit self-lockout/last-admin lockout.
- Moderation report handling: reporter reference, subject, status/reason/timestamps; no unlimited private conversation/field access.
- Manage category taxonomy with validated constraints; avoid deleting referenced categories; authorized source import control if implemented.
- Append audit record with admin actor, action, target, reason, time, minimal safe before/after details and correlation ID. Audit records not editable through normal routes.
- Announcements, appeals, richer audit retention, multi-admin roles and exports are future expansion unless approved.

Test every server permission and mutation; non-admin operations fail closed; never trust frontend route guard. Seed initial admin via explicit protected owner action, not default credentials or startup source.

---

# 16. Frontend information architecture and UI/UX

## 16.1 Route map (logical names; preserve actual implemented paths)

| Navigation | Screen/capability | Roles |
|---|---|---|
| Public | home, product explanation, sign-in/registration, permitted marketplace/mandi discovery | visitor/all |
| Account | verification/reset, profile/preferences, session handling | appropriate account |
| Dashboard | role-specific actual summary and quick actions | farmer/buyer |
| My farms | farm list, create/edit farm, field map/list | farmer |
| Field detail | boundary, crop-cycle, history, observations, weather and actions | owner farmer |
| Crop intelligence | crop recommendation, saved results | farmer |
| Fertilizer | fertilizer recommendation, saved results | farmer |
| Disease detection | upload, score/heatmap, save observation/history | farmer |
| Yield intelligence | supported crop/region/season estimate, unit, scope, uncertainty, saved result | farmer |
| Irrigation intelligence | measured field context, prediction/uncertainty, warnings and history | farmer |
| Weather | local conditions, forecast, source and advisory | farmer; permitted public/buyer context if designed |
| Mandi prices | search, comparable history, nearby market map/list and M06 forecast with cutoff/horizon and source | permitted users |
| Marketplace | browse, listing detail, filters, location and distance | all permitted |
| My listings | draft/create/edit/publish/status | farmer |
| Buyer requests | inquiries, action/status, saved listings | participants |
| Messages | thread list/conversation | farmer/buyer |
| Notifications | event list and read controls | authenticated |
| Analytics | field/marketplace operational metrics | farmer/buyer scoped |
| Knowledge hub | cited search/retrieval and optional grounded answer | permitted users |
| Admin | moderation, data source/operational view | admin only |

Verify real router paths; don't introduce redundant pages for existing screens. A farmer can reach every field-linked function directly from Field Detail (carry authorized field context via route/query/form and validate again server-side).

## 16.2 Design system

- Keep coherent earthy/green agricultural identity with accessible contrast, legible type, consistent spacing, component library already used in repo; do not copy proprietary product screens.
- Distinguish primary action from secondary/destructive. Use real labels ("Draw field", "Save crop recommendation", "Send purchase inquiry") rather than ambiguous icons.
- Context-aware desktop sidebar and mobile navigation; no overflowing tab sets or tiny map controls. Responsive cards/tables, vertical mobile forms.
- First-use empty states instruct real next action. Show skeleton/loading, field errors, partial failure with retry, explicit stale/disabled state, confirmation on destructive actions and success only after API response.
- Form validation aligned with backend schema; units visible adjacent to input; no hidden inferred defaults.
- Accessibility: keyboard/focus order, labels and accessible names, contrast, focus on modal/open/close, alt text for meaningful images, text equivalent for charts and Grad-CAM, map list alternative, screen reader-friendly status.
- Poor connectivity: compression for image upload if appropriate without changing model preprocessing semantics, prevent duplicate submission, bounded retries, clear offline/unavailable message. Full offline sync deferred.
- Use actual backend API contracts; remove static mock values from production. Hide incomplete feature links or show explicit unavailable preview if owner approves.

## 16.3 Key UI acceptance scenarios

1. Farmer first login on a narrow viewport → add farm and field → dashboard updates after save.
2. Field detail → crop/fertilizer forms retain selected field; errors clear and actual saved result visible in timeline.
3. Disease upload → preview + submit → actual service result with limitations/heatmap → save observation on map.
4. Weather and mandi: source/freshness visible; provider timeout does not clear unrelated panels.
5. Marketplace: browse/filter, view details, request, message, see status from both roles.
6. Direct unauthorized route / stale token / forbidden object gracefully returns to correct page or safe error.
7. Admin-only view absent for ordinary user; HTTP access still denied.
8. Desktop and mobile screenshots, keyboard walkthrough, critical a11y tests and browser console/network check.

---

# 17. Data model, API and integration contracts

## 17.1 Logical entities (design, not a claim these tables exist)

Inspect ORM and migrations before deciding on actual names. Reuse existing entities; use additive migration only where required.

| Entity | Key fields / references | Invariants and indexes |
|---|---|---|
| User | id, email/credential, role, active/verified, timestamps | normalized unique email; valid role; no public role elevation |
| FarmerProfile/BuyerProfile | user FK, role-specific data, public locality preferences | unique per role; private data default |
| Session/verification/reset | user, token hash/jti, expiry/revocation, family/usage | single-use/rotation per actual policy, expiry index |
| Farm / farm location | owner, name, optional point/geometry, timestamps/archive | owner index; valid location; field association |
| Field | farm FK, name, polygon, area_m2, revision, archive | farm/owner isolation, GiST, valid geometry |
| CropCycle | field FK, crop, dates/state, optional actual harvest | valid dates, state checks; field/date index |
| SoilObservation | field FK, nutrients/pH + units, observed_at/source | valid supported units/ranges, null for unknown |
| Prediction | owner, field optional, type (M01/M02/M03/M04/M05), model/version, input/result metadata | typed prediction contract; owner-field/date index |
| MandiForecastSnapshot (logical) | supported series/source, model/version, cutoff/issue date, horizon, observed unit, dated estimates and validated interval if available | stable series/cutoff/horizon indexes; keep observed price separate; owner-scoped saved forecast where applicable |
| DiseaseObservation | owner, field optional, prediction FK, point, time, authorized media | scoped point, optional field containment; spatial index as needed |
| Media | owner/purpose, storage key, MIME/bytes, created_at | private/public policy; orphan management |
| Category / CropListing | farmer, category, unit/quantity/price, public point, state, timestamps | nonnegative appropriate amounts, valid state; public spatial/index filters |
| Favorite (optional) | buyer, listing | unique buyer+listing |
| PurchaseRequest | listing, buyer, seller reference/derived, request quantities/status | participants; allowed transitions; idempotency key |
| Order/reservation (conditional) | request/listing, snapshot, reservation/fulfillment state | atomic stock policy, exactly-once transitions |
| Message / thread | participants, optional listing/request context, content/read_at | participant guard, stable cursor/index |
| Notification | recipient, type, related ID, created/read_at, dedupe | recipient/date/read index, safe typed refs |
| MandiMarket | stable source market key, region, location/source | unique approved source key, GiST for located |
| MandiPrice | market, commodity/variety/unit, date, price range, source | unique source key, consistent price check, composite query index |
| ImportRun | provider/source, checksum/version, status and counts | idempotent import history, source freshness |
| WeatherCache/metadata | normalized location key, valid_at/fetched_at, source, payload, TTL | bounded storage; no sensitive general logs |
| KnowledgeDocument/Chunk | source/license/version/page/section/content/index key | reproducible index; approved sources only |
| ModerationReport/AdminAudit | actors/target/action/reason/status/timestamp | explicit admin guard; immutable minimal audit |
| ProductEvent (optional) | consent-safe event type, actor ID/pseudonym, timestamps | avoid raw secrets, private coordinates/messages; retention |
| Job/Outbox (if needed) | dedupe key, action/payload ref, state/retry count, times | retry safety, bounded lease/recovery, no unnecessary architecture |

### Relational invariants
- Foreign keys prevent orphaned domain records except explicitly designed archive/retention semantics.
- Owner scoping via authenticated ID and joined parent relationship, not client-submitted owner field.
- Unique/dedupe keys for registration, source imports, idempotent requests and event generation.
- CHECK/decimal constraints on prices/quantities where appropriate; dates and enum alignment validated in ORM/API/migrations.
- Transactions for message + notification, request transitions, field edits and any reserve/fulfill behavior.
- Read paths paginated and bounded. Avoid N+1, calculate dashboard aggregates in DB and scope before aggregation.

## 17.2 API inventory and proposed gaps

Treat this as a contract checklist; exact current endpoints/methods must come from actual OpenAPI/router inspection. Only the two ML main endpoint path names below are historical recorded routes. All other example paths are illustrative under existing API prefix, not directives to introduce duplicates.

| Family | Operations to support | Access |
|---|---|---|
| Auth/account | register, login, refresh, logout, verify, reset/change, me/profile | public limited/authenticated |
| Farms/fields/maps | list/create/read/update/archive, validated boundaries, area, imports, field history | farmer owner |
| Crop cycle/soil/observations | create/list/detail/edit/archive by field as appropriate | farmer owner |
| Crop ML | `/api/v1/crop-recommendation`, result/history/model context | farmer |
| Fertilizer ML | `POST /api/v1/fertilizer-recommendation`, result/history | farmer |
| Disease ML | predict multipart image; save/list observation, explanation media | farmer owner |
| Yield ML | predict via validated crop/region/season/features; save/read estimate with scope/unit | farmer owner |
| Irrigation ML | predict using actual supported measurements; save/read result and warning context | farmer owner |
| Mandi Forecast ML | forecast approved series and horizon; cutoff/source/model metadata + distinct dated estimates | permitted users; owner for saved personal history |
| Weather | current/forecast by approved location, field weather | permitted/owner |
| Mandi | market/prices filters, history, nearby, source status | permitted public |
| Listings | categories, browse/search, detail, draft/create, owner list, edit/status, image | public subset/farmer owner |
| Inquiries/orders | create, list received/sent, detail, respond/withdraw/transition | parties |
| Favorites | list/add/remove | buyer |
| Messaging | thread list, paginated messages, send, mark read | parties |
| Notifications | list/filter, unread count, read one/all | recipient |
| Analytics | farmer/buyer scoped summaries and series | owner role |
| Knowledge | search, optional grounded answer, source details | permitted |
| Admin | user/moderation/audit/category/import controls | admin |
| Operational | liveness, readiness, version/diagnostic metadata without secrets | public minimal/private detail |

### API conventions
- Preserve existing response conventions and version prefix; do not rename working API. For new endpoints publish OpenAPI schemas and contract tests.
- Validate strict bounded inputs (strings, enums, coordinates, page size, dates, multipart sizes); use structured Pydantic schemas.
- Consistent status/error codes, safe human-readable message and correlation ID (adapt existing). No raw stack trace.
- 401 missing/invalid auth; 403 inappropriate role; object not accessible uses chosen safe 404/403 policy consistently; 409 conflict/invalid state/concurrency; 422 invalid schema; 429 quota; dependency unavailable explicit 503/504 as appropriate.
- Cursor or offset pagination per existing API with stable order, max limit, deterministic next cursor.
- Request idempotency for repeat-worthy writes. Define behavior for duplicate key/different payload, completion, transient failure.
- Contract evolution additive and backward compatible; update frontend types, test fixtures and migration docs together.

## 17.3 Example logical exchange (illustrative only)

```text
Farmer selects field F -> application validates F belongs to caller.
API calls crop service with unchanged model-specific feature payload (not private polygon).
ML service returns class/result + model metadata.
API validates output and writes owner+field+model-version prediction.
UI gets prediction ID and summary.
Field timeline reloads actual saved prediction, even if current model changes.

Buyer sets location L and radius R -> API validates coordinates, radius and filters.
PostGIS filters active public listings with consented location by ST_DWithin.
API returns public listing data + straight-line distance; not farm-private geometry.
Buyer sends purchase inquiry with idempotency key.
Database persists inquiry and relevant notification atomically.
Farmer responds through authorized state transition; buyer sees updated timeline.
```

## 17.4 Migration and schema rules

- Check exact head, version and ORM schema now; no parallel conflicting migration IDs.
- Alembic explicit upgrade/downgrade where safe, migration tested on empty disposable DB and representative pre-existing synthetic rows.
- For destructive or incompatible change, owner decision, backup, data migration/validation and rollback plan; don't drop real DB or mutate user rows as tests.
- Do not run migrations/seeding on routine API startup. Release runner handles migrations once deliberately.
- Validate extensions and privileges on target PostGIS; database user for application should be least privilege; separate migration role if feasible.
- Verify constraints before adding to nonempty database; report inconsistent rows rather than auto-correct without policy.
- For concurrent agents, schema/contract owner serializes revisions and reviews all migrations before merge.

---

# 18. Security, privacy, performance and reliability requirements

## 18.1 Threat model / controls

| Threat | Required control and evidence |
|---|---|
| Account takeover | securely hashed passwords, throttled auth, session expiration/rotation/revocation and safe reset/verification |
| IDOR / broken access control | server role + object ownership in every query/mutation; two-user cross-role tests |
| Privilege escalation | no public admin role assignment; protect admin bootstrap, prevent last-admin lockout |
| Injection / XSS | parameterized ORM/query input, strict schema, no unsafe HTML/URLs, safe rendering and appropriate headers |
| CSRF / token theft | review actual token/cookie mechanism, same-site/CSRF defenses if ambient cookies used, HTTPS, strict CORS, no sensitive token logs |
| Upload abuse | byte/pixel/format limits, re-encoding and metadata cleanup, random storage keys, private media access, rate/size limits, no executable content |
| Resource exhaustion | bounded pagination/radius/vertices/images/ML context, inference concurrency, quotas/timeouts, no unbounded jobs |
| SQL/geometry edge cases | safe parameters, valid SRID/geometry, finite numbers, checked bounds, indexed queries |
| Location/privacy exposure | exact geometry and disease observations owner-only, public approximate location consent, no private coordinates in public payload |
| Cross-user data aggregation | scope before querying/aggregating; tests with overlapping resource IDs/data |
| Provider/API misuse | server-side keys, rights/quotas, bounded retry/cache and explicit stale/disabled policy |
| ML/RAG unsafe output | model version/limitations, reject unsupported input, evaluated uncertainty, grounded citations, retrieved text untrusted |
| Data loss | migration/release backup, restore rehearsal, media persistence, transactions and archival policy |
| Supply chain/secrets | lock dependencies, dependency/security scan, no secret/artifact/raw dataset leakage, provenance/hash checks |

Security headers, allowed hosts, CORS, production settings, proxy trust, error redaction, rate-limit behavior and async client timeouts must be reviewed in target environment, not only unit tests. Review developer/admin data access; logs and exports should not expose PII. Follow data access/retention/deletion policy appropriate to actual usage and jurisdiction; commercial launch requires separate compliance review.

## 18.2 Nonfunctional targets (proposed engineering budgets, not measurements)

Set and confirm budgets in R00 based on hardware/provider limits; adjust transparently after baseline measurements. Core user actions must never hang indefinitely.

| Domain | Provisional target / strategy | Measurement |
|---|---|---|
| Non-ML API | p95 around 500 ms for warmed local normal CRUD under modest documented load; tune based on evidence | p50/p95, throughput, errors, DB version/size/load |
| Spatial search | p95 around 1 s for representative synthetic local dataset; bounded radius and indexed path | query EXPLAIN + API timing |
| Crop/fertilizer inference | low-second interactive user experience; benchmark service and end-to-end separately | cold/warm p50/p95 and errors |
| Disease inference | bounded CPU request time, ideally a few seconds without heatmap; measure Grad-CAM separately | model size, CPU/RAM, cold/warm and concurrent latency |
| M04–M06 inference | interactive lightweight CPU inference or bounded forecast job if justified; independent artifact readiness and validated cutoff/feature schema | per-model cold/warm latency, supported/missing-input cases, CPU/RAM |
| Weather/mandi dependencies | explicit bounded timeout, stale fallback if policy, no blocking unrelated page | provider failure and freshness tests |
| Knowledge retrieval | interactive retrieval; local generation optional and independently budgeted | latency, recall, citation validity, failure |
| Availability | graceful partial degradation; label student/free-tier cold start/quotas | smoke tests and uptime logs where available |
| Frontend | usable on phone and keyboard; avoid large initial media bundle | production build, Lighthouse/axe/browser observations |
| Data integrity | no unauthorized cross-owner read/write; no duplicate critical event on replay | negative/integration/concurrency tests |

These targets are intentionally not resume claims. If a target is missed, determine whether it is release-blocking for functionality/safety or record known limitations and tune only if useful. Never report a benchmark without reproducible test method.

## 18.3 Observability and health

- Structured logs with correlation/request ID, route/service, error class, status, duration, model version/operation and provider freshness status. Redact secrets, tokens, private text and location details.
- Liveness indicates process running; readiness validates required startup dependencies/artifact as policy. Independently report degraded optional weather/knowledge/ML so failure doesn't incorrectly disable unrelated core service.
- Track API errors, timeouts, inference failures, slow queries and import freshness; simple log-based or metrics-based dashboard acceptable.
- External alert delivery optional unless actual operations require it; add alert destinations only with approval.
- Explicit runbooks for ML artifact failure, DB unavailability, provider rate limit, stale data, disk/media exhaustion and failed migration.
- Retry transient safe reads only with cap/backoff; write operations require idempotency policy; no retry storms.

---

# 19. Verification strategy and release gates

## 19.1 Test layers

| Layer | Cases | Where/when |
|---|---|---|
| Static | syntax, lint, type-check, dependency/secret scan, build | every meaningful patch, CI |
| Unit | pure validation, service logic, geometry/error policies, state transitions, schemas | fast local CI |
| Security | role/owner guard, malformed input, unsafe uploads, config, token lifecycle, provider errors | every change impacting boundaries |
| Database integration | real PostgreSQL/PostGIS, Alembic, constraints, transactions, spatial queries, cursor, aggregation | isolated disposable target |
| ML inference | artifact digest, readiness, input/output, preprocessing parity, real prediction, failure | each service |
| ML evaluation | held-out performance, leakage guards, calibration/limits, per-class metrics, actual hardware | independent ML track |
| Frontend | Vitest/testing-library, forms, loading/error/empty/disabled, a11y, role navigation | feature commits |
| Contract | backend OpenAPI/DTO and frontend/service adapter schemas, response parsing and error mapping | integration checkpoint |
| Browser E2E | actual running API + UI + safe test data; farmer/buyer/admin journeys | before release |
| Provider | mocked deterministic failure/staleness; controlled authorized live smoke | provider integration |
| Performance | defined synthetic dataset size, query plans, latency and load; no real-user claims | release candidate |
| Production smoke | registered/approved accounts, real services, DB, provider state, media persistence | post-deploy |

Mock dependencies in unit tests, but never substitute mock results for a verified live end-to-end product. Report skipped, failed, xfailed, blocked and flaky cases separately. Tests cannot be "green" by skipping relevant functionality or weakening assertions.

## 19.2 Safe disposable DB procedure (historically documented; read current code before execution)

**Never point tests at development or production DATABASE_URL.**

1. Use isolated PostgreSQL/PostGIS cluster/service. Prior working environment recorded PG18.4/PostGIS3.6.2; confirm current actual versions. If deploying PG16/PostGIS3.4 or another version, test it independently.
2. Dedicated test DB name containing both `test` and `disposable` (historical example `krishinect_test_disposable`), dedicated credentials and required PostGIS extension privileges. Verify parsed target DB name, host and port locally; do not print password. Do not reuse/drop existing unknown DB.
3. Historical gate expected `TEST_DATABASE_URL` scheme `postgresql+asyncpg://`, not fallback to normal .env database.
4. Historical flags: `APP_ENV=test`, `KRISHINECT_ALLOW_TEST_DB_MUTATION=1`, `KRISHINECT_TEST_DB_DISPOSABLE=YES`, test-only `JWT_SECRET_KEY` at least 32 characters. Check current fixture variables; process-only credentials/flags; do not persist into production.
5. From backend, after verified approved target, run actual suite (historical example `python -m pytest -q tests`). Migrations persist in disposable DB even when test rows roll back.
6. Verify migration chain and PostGIS extension, run failure/concurrency checks, preserve test report. Clean/reset only dedicated verified test DB with owner authorization as required.
7. If credentials/target are missing, report blocker; don't fall back to unsafe database or claim skipped suite verified.

Additional Windows note: past async socketpair/browser issues were observed; use suitable Linux CI/isolated test environment for reproducible verification rather than masking failing tests.

## 19.3 Test inventory requirements

Minimum coverage areas:
- Identity/session expiration, wrong role, ownership, concurrency and error redaction.
- GIS geometry validity, bounds, import atomicity, area tolerance, meter-radius semantics, spatial index, revision/archive and point containment.
- All six M01–M06 input/output contracts, model warnings/version, persistence, timeout/unavailable and cross-owner history; M04 regional/season holdout, M05 label/soil-moisture/units/guard checks, M06 chronological backtest, cutoff/forecast-horizon/data-gap checks.
- Market data ingestion idempotency, source/date/deduplication, wrong units, stale data, missing coordinates.
- Listing publication/visibility/state and upload abuse/authorization; inquiry flow and failure/idempotency; inventory races if enabled.
- Messaging notification transaction rollback and pagination/read states.
- Dashboard aggregation, date/role scoping, no mock/event misrepresentation.
- Knowledge source/citation correctness, unanswerable queries and malicious retrieved content; runtime unavailable.
- Admin role guard, audit mutation, safe suspension/reactivation.
- Browser role navigation, real data, field map edits, mobile layout, loading/error/disabled and a11y.
- Deployment health, CORS/TLS, backups, persistent storage, migration compatibility and provider status.

## 19.4 Release gate policy

**G0 Scope/audit:** confirmed Git baseline, exact repository status, accepted R1 MUST/TARGET/R2, schema/contract decisions, test DB safe, ownership boundaries.
**G1 Core stable:** existing auth/session/listing/communication regression suites and previously blocked DB tests resolved or concrete blocker; no untriaged critical defects.
**G2 Product slice:** field create/edit/history + preserved crop/fert inference + marketplace/inquiry + communication verified end-to-end.
**G3 Intelligence:** all six qualified M01–M06 models with individual evaluation, artifact, actual inference, API/UI and persisted history or forecast context, spatial proximity/weather/mandi source truth, analytics and optional knowledge/admin delivered per frozen scope. No module counts as complete from a notebook or placeholder alone.
**G4 Release candidate:** current full relevant tests, frontend type/lint/build, safe real E2E, no P0/P1 security/data integrity defects, documented limitations/disabled features, clean reviewed commits and deployment config.
**G5 Production:** health/readiness, migration, storage persistence/restore plan, authorized live smoke, source/model version check, rollback and monitoring, no exposed secrets or cross-user leakage.

Go/no-go owner review at G4 and G5. All six models are owner-confirmed MUST workstreams; do not silently reduce this scope. If valid data, model quality, compute or deployment blocks a model, report the named blocker and recovery options immediately; owner must explicitly approve any revised date or narrower beta. Never claim a complete six-model release without six verified models.

---

# 20. Deployment, infrastructure and operations

## 20.1 Deployment requirements

- Public frontend served securely; API reachable over HTTPS and correct allowed origin.
- PostgreSQL with required PostGIS extension and verified compatible versions, connection limits and secure network/credentials.
- Independent M01–M06 model inference capabilities reachable privately by backend (logical service boundaries preserved; compatible lightweight tabular models may share a supervised process if resource constraints warrant and contracts/readiness remain separate); artifact storage/checksum verification and sufficient CPU/RAM/disk. No raw dataset in deployment and no runtime training.
- Durable media storage, including access-controlled disease/field images. Avoid persistent data on ephemeral service disks.
- Environment configuration/secret management, production mode, host/CORS/proxy settings, separate migration execution.
- Approved weather/mandi providers, maps/tile usage, optional SMTP and local knowledge generation only if feasible and configured; clear disabled states.
- CI/build pipelines, versioned artifact/release commit, readiness checks, monitoring and backup/restore.
- Budget: zero- or very-low-out-of-pocket aim using eligible student/cloud credits where possible; actual terms/quotas, PostGIS support, free-tier sleep, private networking, persistent volumes, ports, CPU/RAM and expiration must be verified before selecting host. No guarantee of permanent free hosting.

## 20.2 Deployment architecture options to evaluate

**Option A (preferred if credits and resources permit):** static frontend + cloud app/VM service(s) for FastAPI and independent model processes + managed or native PostGIS DB + persistent private/public media storage. Model APIs private. Separate prices/storage/credit limits and backup responsibilities verified.

**Option B:** one adequately sized cloud VM with isolated venvs/process supervisors for backend/model services and native PostGIS (or managed DB); reverse proxy and TLS, private loopback model ports, persistent disks and documented backups. Avoid overloading one small VM with disease and local LLM. Fewer services may reduce overhead but introduce single-point failure; disclose.

**Option C (feature-limited beta):** deliver production core with all available essential services and honest disabled optional knowledge generation/provider features if provider rights or budget unavailable. Do not describe non-deployed disease/crop/fertilizer as live.

Do not rely on a service running on Meghna's laptop for a public deployment expected to work when the laptop is off. Local runtime can support development or an explicitly local-only demonstration, not 24/7 availability. Choose provider only after confirming actual current plans/credits and license constraints. Cloud container builds are optional; Docker remains deferred in local workflow.

## 20.3 Production config checklist

Confirm actual config names from repo. Historical variables include `DATABASE_URL`, `JWT_SECRET_KEY`, `CORS_ORIGINS`, ML service URLs, upload limits and weather provider controls. Proposed additional categories: environment/debug, public frontend/base URL, allowed hosts, private model URLs/timeouts, storage root/credentials, email/provider settings, source freshness/jobs, logging/metrics, rate limits. No secrets committed.

- Separate dev/test/prod configs; guard against localhost/wildcard production values where applicable.
- Lock dependencies and reproducible Python/Node build; document startup commands for each process and health check.
- Deploy database/migrations deliberately using migration credentials; verify schema head and PostGIS; backup before nontrivial upgrade.
- Start model services, verify artifact readiness/model-info; start backend, check readiness/errors; deploy frontend and check base URL/CORS.
- Configure scheduler only for approved import jobs; no destructive startup actions and no demo data in production.
- Verify actual media persistence after controlled restart, backup retention policy, restore test using isolated DB.
- Configure HTTPS/security headers, logs, alerts where available, restart policy, cost/quota monitoring.

## 20.4 Runbook / incident response

| Incident | Immediate action | Recovery verification |
|---|---|---|
| DB unavailable | stop risky writes; expose safe dependency failure; inspect network/limits/credentials without logging secrets | database readiness + controlled read/write smoke |
| Migration failed | stop release; preserve backup and logs; do not re-run blindly; review data/extension privileges | compatible repair/rollback approved and tested |
| Inference artifact invalid | fail readiness, publish unavailable state, preserve manifest; rollback to verified artifact | correct checksum and real prediction |
| ML service overload | bound concurrency/load, disable nonessential Grad-CAM or local generation honestly, adjust service resources | latency/error benchmark and functional smoke |
| Weather/mandi down | use only labeled allowed stale cache/historical records or unavailable state | verified fresh source/import run |
| Upload disk failure | reject new uploads safely, preserve references, check storage/quota and cleanup policy | controlled upload/read/delete and restart persistence |
| Credential exposure | revoke/rotate affected secrets, audit impact and redeploy securely | old credential invalid and new config verified |
| Regression after deployment | use rollback commit/artifact/migration strategy; irreversible migration requires forward-fix or backup restoration | full smoke and data integrity |
| Unexpected cost/quota | pause nonessential jobs/services, review credits/limits, notify owner | cost guard and approved revised config |

## 20.5 Deployment evidence packet

Record host architecture, deployment date, commit ID, URLs, environment versions (not secrets), migration revision, model artifact versions/checksums, approved source/freshness, test summary, CI link, screenshots or smoke log, known limitations and rollback instructions. Ensure no real data or secrets in public docs.

---

# 21. Product validation, engineering metrics and portfolio positioning

## 21.1 Actual usage and KPI plan

Validate with consenting users/known testers after deployment. Separate functional synthetic scenarios, pilot testing and genuine users. No fabricated onboarding or analytics counts.

Possible events (collect only if appropriate/policy approved): account registration, completed profile, farm/field saved, successful recommendation by type, saved disease observation, listing published, inquiry created/responded, knowledge search. Use minimal identifiers, UTC timestamps, no sensitive exact locations/images/messages in general analytics. Account-level distinct counts, not raw pageviews as users.

| Metric | Definition / evidence |
|---|---|
| Pilot users | distinct consenting real accounts in defined observation window, exclude synthetic/admin/test |
| Activation | eligible users completing defined meaningful action (e.g., farmer maps field + requests recommendation) |
| Meaningful workflow completion | actual persisted field → prediction/observation, or buyer inquiry → response |
| ML success rate | successful real valid requests / eligible attempts, distinguish validation vs availability |
| User feedback | structured feedback on clarity, mobile use, confidence explanations, map and marketplace; record actual respondents |
| GIS robustness | validated geometry/spatial queries, measured query timing at stated synthetic scale |
| Reliability | latest passing unique automated tests by suite, coverage metrics if measured, explicit skips/failures |
| ML performance | final held-out metrics per model, dataset sizes, train/test split strategy, limitations |
| Engineering scale | actual tracked source LOC (exclude data, dependencies, generated files), actual routers/APIs/services/migrations enumerated |
| Deployment | reachable release URLs and verified process/data persistence, uptime/latency only if measured |

Plan a small structured pilot after readiness; recruit actual farmers/agriculture-informed testers if possible for product relevance and technical testers for engineering feedback. Do not call family/friend technical tests agricultural field validation unless that is true. Record feedback, defect list, user consent and next iteration.

## 21.2 Demo and resume story

Recommended narrative: map a farm → save field → real crop/fertilizer prediction → qualified yield and irrigation intelligence → detect disease from real supported image and inspect heatmap → see field timeline and location-based weather/market data with sources and backtested price forecast → publish produce → buyer discovers and sends inquiry → farmer responds → dashboard shows actual activity.

Portfolio structure:
- Live product link (only when accessible), GitHub link, concise technical README, architecture/data flow diagram, screenshots/video, model cards, API docs, test summary, setup/runbook.
- Describe integration/differentiation rather than model accuracy alone. Use actual test counts, model results and spatial/engineering measurements verified at release.
- Do not claim disease model generalized to real-world farms unless assessed separately. Do not present pilot as production adoption or reported inquiry value as sales.
- Flagship project skills: applied ML/DL, CV/explainability, data quality, geospatial database, full-stack software, secure REST, reliability, product development and deployment.
- After release: create separate project study guide covering Python/FastAPI, ORM/SQL/PostGIS, auth/security, ML training/evaluation, explainability, provider data, RAG and system design/interview walkthrough. Theory study is deferred so it does not block implementation.

---

# 22. Dependency-ordered product development phases

## 22.1 How phase numbering works

The existing root repository roadmap is authoritative for historical phase numbers. **R00–R10** below are a *release execution overlay*, not replacements or completion claims for existing phases. In R00 map every work package to actual existing roadmap IDs and update tracking documents with exact evidence. Historical audit mapped foundational work to original phases 2/4/16/17, existing feature validation to 5–10/14–16, ML/RAG to 11–13, release to 19–20; verify actual root roadmap text before using that mapping.

Status for all new tasks starts **OPEN / RECONCILE** unless evidence shows complete. Checkboxes are to be updated after the owner and implementation agents verify actual results.

## R00 — Product scope, repository audit and exact baseline (G0)

**Owner / lead:** Meghna + ChatGPT architecture; Claude read-only audit; Codex ML baseline review.\
**Dependency:** none. **Target:** 26 Dec first session.

- [ ] R00.1 Inspect Git branch/HEAD/upstream/status, staged/unstaged/untracked and recent commits; identify existing owner changes, generated files and large artifacts. No reset/checkout/clean/push.
- [ ] R00.2 Read root roadmap, status, engineering logs, manual actions, migrations, actual routers/models/schemas/services/frontend routes, ML service folders/notebooks. Verify latest auth/Phase 04 fixes and audit discrepancies.
- [ ] R00.3 Produce table of every F01–F27: actual implemented/verified/partial/placeholder/blocked, exact paths, tests, dependencies, gaps and original roadmap IDs.
- [ ] R00.4 Review scope priorities, inquiry vs reservation, admin minimum, knowledge search vs generative RAG, archive policy, public location, data sources, image retention, provider and deployment budget. Owner approves explicit R1 scope.
- [ ] R00.5 Verify isolated DB configuration availability; review current fixture gates, dependencies, runtime versions and safe test commands.
- [ ] R00.6 Review M01/M02 artifact metadata and M03 manifest/notebook output; inspect M04–M06 scaffold/data availability and provenance, identify each target and split policy, freeze model-specific API/result contracts and shared field/history links.
- [ ] R00.7 Freeze high-level API/entity contracts and file ownership; identify required migrations and designate single schema merger.
- [ ] R00.8 Record exact release work list with estimated effort, dependency graph and blockers for all six models plus platform; freeze four-new-notebook maximum and dataset feasibility checkpoints. Create no speculative rewrites.

**Deliverables:** current repository evidence matrix, frozen scope/decision register, verified baseline commit/dirty state, safe test setup plan, contracts, phase mapping.\
**Exit:** owner agrees scope and parallel work boundaries. Any credential blocker immediately reported; safe non-DB ML/UI work can continue but verification remains open.

## R01 — Stabilize foundation and close historical Phase 04 verification (G1)

**Lead:** Claude platform. **Depends:** R00 credentials/audit. **Target:** 26 Dec.
- [ ] R01.1 Confirm A1 safe errors/config, A2 no runtime migrations/seeds, A3 domain integrity and current migrations.
- [ ] R01.2 Recover approved disposable PostGIS connection and run clean migration/integration verification.
- [ ] R01.3 Rerun complete backend/security suites and existing frontend tests/build; account for 56 historically blocked DB integration cases, exact current test count may differ.
- [ ] R01.4 Resolve auth/session, dashboard, listing, messaging, notification defects found by tests. Do not regress completed functionality.
- [ ] R01.5 Browser smoke on actual app; verify accessibility/responsive critical paths and network errors.
- [ ] R01.6 Preserve M01/M02 services/artifacts; run existing suites and backend model-call smoke.
- [ ] R01.7 Document baseline, exact passing/failing/skipped results, fixes and remaining blockers; scoped checkpoint commit after review.

**Exit:** existing baseline works under real disposable DB and actual browser, or documented specific blocking prerequisite. Core cannot be declared stable if relevant tests remain skipped due to unresolved target access.

## R02 — Field-first GIS and farmer workspace

**Lead:** Claude platform, schema merger. **Depends:** R00 contract + R01 safe DB (UI prep can overlap). **Target:** 26–27 Dec.
- [ ] R02.1 Reuse existing farm_location/maps service and migration; resolve farm vs field structure and legacy data.
- [ ] R02.2 Implement required field geometry editing/validation, computed area, revision/archive, owner scoping and index/query tests.
- [ ] R02.3 Add crop-cycle/soil/field activity persisted records and field detail/timeline.
- [ ] R02.4 Create/preserve shared prediction-history and observation contract; connect M01/M02 without modifying inference model inputs.
- [ ] R02.5 Build dashboard field context and direct navigation; map and list controls with mobile/a11y.
- [ ] R02.6 Verify actual two-account PostGIS flows, known fixtures area, geometry validation, archive and performance/query plans.
- [ ] R02.7 Record API/schema evidence and commit; pass frozen contracts to M03–M06 and market work.

**Exit:** field is persistent center of farmer product; real mapped/edited field with authorized history and accurate area.

## R03 — Existing crop/fertilizer integration completion

**Lead:** Codex verifies models; Claude integrates history/UI. **Depends:** R00; field attachment R02. **Target:** 26–27 Dec.
- [ ] R03.1 Verify original checksums, feature/encoding schema, evaluation metadata, service startup and health.
- [ ] R03.2 Adapter/backend test success, failure/timeout/malformed response and field owner check.
- [ ] R03.3 UI input units, required unknown inputs, actual model result/explanation/limitations.
- [ ] R03.4 Persist result/version/context, optional field association, history and timeline; no re-inference for historical read.
- [ ] R03.5 Real local end-to-end and reproducible model test summary.

**Exit:** existing two modules work in integrated farmer workflow without retraining/API-contract changes.

## R04 — All remaining ML development: M03–M06 to verified artifacts (D0–D4 + A0–A4)

**Lead:** Meghna + Codex, ChatGPT review. **Depends:** R00 data/contracts; independent M03 training and offline M04–M06 training use approved datasets, not unfinished platform APIs. R05 supplies/normalizes production inputs and historical series in parallel. **Target:** 26–28 Dec, data/CPU-dependent. One consolidated notebook per model; 4 new notebooks maximum.
- [ ] R04.1 ML03.0 confirm manifest/split/normalization and environment.
- [ ] R04.2 ML03.1 custom CNN notebook, sanity checks, CPU pilot, baseline training/evaluation.
- [ ] R04.3 ML03.2 improvement/feasible transfer comparison, choose validation-based deployable model.
- [ ] R04.4 ML03.3 frozen test evaluation, failure/uncertainty/domain limits.
- [ ] R04.5 ML03.4 Grad-CAM examples and sanity checks.
- [ ] R04.6 ML03.5 package verified artifact, model card, dependency/config/checksum.
- [ ] R04.7 ML03.6 real inference service, validated uploads, readiness/model metadata, tests, API smoke.
- [ ] R04.8 document what comparisons actually ran; if CPU infeasible, prioritize validated lightweight baseline; do not invent results.

- [ ] R04.9 M04: approve actual yield dataset/target/unit/granularity, grouped or chronological split, naive baseline and compact regression model; evaluate, export and test artifact/API.
- [ ] R04.10 M05: approve defensible observed irrigation labels and feature availability; evaluate classification/regression with asymmetric errors, explicit guardrails and uncertainty, export and test artifact/API.
- [ ] R04.11 M06: approve actual dated mandi series and cutoff/horizon; naive/seasonal baseline, rolling backtest, lightweight model selection, intervals/limitations, export and test artifact/API.
- [ ] R04.12 Freeze all six artifact checksums, model cards, field/series contracts and service readiness; record separate metrics/limits and blocked status for each. Validate model performance before integrating.
- [ ] R04.13 Keep notebook count to four or fewer, reuse preprocessing and package helpers, no separate theory/EDA/evaluation notebooks. Coordinate overnight CNN CPU job with small tabular tasks without memory thrashing; no parallel heavy jobs on 15.4 GiB machine.

**Exit:** M03–M06 have reproducible qualified artifacts, individual real inference contracts and tested services, and M01/M02 preservation verified in R03; ready for R08. Training is never transferred to production runtime.

## R05 — Localized weather, mandi and spatial discovery

**Lead:** Claude. **Depends:** R00 provider decision and R02 geometry/contracts. **Target:** 27–28 Dec.
- [ ] R05.1 Audit existing provider/cache and mandi data/query implementation; verify source rights/config with owner.
- [ ] R05.2 Approved weather provider integration, field location, freshness/stale/disabled semantics, tests/live smoke.
- [ ] R05.3 Mandi source schema + ingestion, provenance, idempotency, validation, correction, source status; provide M06 consistent historical series/cutoff metadata and valid production inputs.
- [ ] R05.4 Source-based mandi location data and PostGIS nearby search; distance and missing coordinate semantics.
- [ ] R05.5 Implement permitted public listing location and distance-based marketplace discovery; secure location privacy.
- [ ] R05.6 UI filters, price trends and nearby lists/map, source/date/units plus partial failure. Prepare M06 forecast panel and observed-versus-predicted series separation; actual model wired in R08.
- [ ] R05.7 Verify spatial query indexes and source fidelity, no fake live records or private geometry exposure.

**Exit:** real verified local context where providers approved; otherwise explicit historical/unavailable state approved and limitations recorded. Location discovery proven with safe fixtures and source data where available.

## R06 — Marketplace ecosystem, requests and communication

**Lead:** Claude. **Depends:** R01 marketplace/auth baseline; spatial part R02/R05. **Target:** 27–28 Dec.
- [ ] R06.1 Confirm listing states, units, image purpose/storage policy; finish lifecycle/details/browse.
- [ ] R06.2 Implement persisted buyer inquiry with participant authorization, validation, idempotency and response/withdrawal.
- [ ] R06.3 Connect messaging and notifications atomically; read-state/paging and inbox workflow.
- [ ] R06.4 Buyer dashboard actual request activity, optional favorites; farmer view relevant status.
- [ ] R06.5 If approved and time allows, implement concurrency-safe reservation/order and tests; otherwise explicitly defer payments/order/ratings beyond inquiries.
- [ ] R06.6 Validate full farmer-publish → buyer-discover → buyer-inquire/message → farmer-respond with two actual user accounts and negative tests.

**Exit:** meaningful crop exchange, not simulated commerce. Inquiry semantics clearly shown.

## R07 — Analytics, knowledge hub and minimum admin

**Lead:** Claude; Codex supports knowledge retrieval evaluation only if available. **Depends:** R02/R05/R06 backing data and approved corpus/admin policy. **Target:** 28–29 Dec.
- [ ] R07.1 Implement owner-scoped field/marketplace metrics and dashboards with documented definitions and fixtures; no invented revenue.
- [ ] R07.2 Fill R1-approved minimal admin moderation/audit and operational view; test authorization and last-admin policy.
- [ ] R07.3 Curate licensed/approved corpus, metadata, retrieval index with actual search and source citations.
- [ ] R07.4 Evaluate retrieval on held-out question set; local-generation viability check; implement citation-grounded answer only if runtime and compute pass.
- [ ] R07.5 Connect relevant knowledge links to disease/field detail; distinguish knowledge search vs generation.
- [ ] R07.6 Complete feature-specific tests and document unavailable/deferred optional areas.

**Exit:** no analytics without real data, no unsafe admin paths, no fabricated knowledge output. TARGET features that miss readiness are not represented as operational.

## R08 — Integrate all six ML workflows and product polish (G2/G3)

**Lead:** Claude platform + Codex inference contract. **Depends:** R02, R04 actual M03–M06 artifacts, R03, R05 provider/mandi source semantics; other product slices converge. **Target:** 28–29 Dec.
- [ ] R08.1 Register actual disease adapter/API, signed or private service boundary as necessary, strict upload validation and error mapping.
- [ ] R08.2 Connect UI to real inference, score semantics, Grad-CAM, unsupported-image warnings, save observation.
- [ ] R08.3 Field-linked geotag, marker, private media, history and timeline; verify inside/outside policy and owner access.
- [ ] R08.4 Cross-feature navigation, dashboard refresh, mobile map/forms/chart accessibility, all empty/loading/failure states, remove production mock data.
- [ ] R08.5 Real north-star workflow across model services + field + market + inquiry, and service/provider failures.

- [ ] R08.6 Integrate actual M04 yield estimate with scope/units/season/uncertainty and saved field context; verify that regional estimate is never described as a validated farm-level prediction.
- [ ] R08.7 Integrate actual M05 irrigation screening/decision support with measured soil/weather/stage inputs, availability/guardrail display, saved activity/history and no unsupported water prescription.
- [ ] R08.8 Integrate actual M06 forecast with correct commodity/variety/market/unit, cutoff, horizon, interval/uncertainty, observed-versus-predicted chart and stale/insufficient history states.
- [ ] R08.9 Exercise each of six model APIs through actual UI, valid/invalid/unsupported and service failure paths; confirm persisted owner/series context and readiness; verify all six have real outputs, no placeholders.

**Exit:** connected actual product; each M01–M06 prediction originates from a qualified service and passes actual end-to-end integration. The six-model gate cannot be skipped.

## R09 — Release-candidate stabilization and freeze (G4)

**Lead:** all tracks, ChatGPT reviewer. **Depends:** all R1 planned work. **Target:** 29 Dec.
- [ ] R09.1 Freeze feature changes; triage P0 security/data loss/access failures, P1 core workflow failures, then P2 polish. Unresolved P0/P1 block release.
- [ ] R09.2 Run entire current test matrix: syntax/lint/types/build, security, real DB integration/migrations, service tests, ML artifact validation, frontend, browser E2E.
- [ ] R09.3 Cross-role, error/degradation, storage/privacy, concurrency, spatial index and data provenance review.
- [ ] R09.4 Measure representative performance and memory across all six model services plus platform; verify per-model evaluation/manifest, latency, known limits and data compatibility.
- [ ] R09.5 Reconcile actual implemented vs verified status, release notes and rollback/backup plans.
- [ ] R09.6 Review explicit staged diffs, deterministic builds/lockfiles, secret scan and artifact placement. Commit scope; owner approves release, push only by authorization.

**Exit:** signed-off release candidate, actual evidence. If scope cannot be completed, owner approves narrower honest release or revised date.

## R10 — Deployment, production acceptance and closeout (G5)

**Lead:** Meghna + deployment support (Claude/Codex as needed). **Depends:** G4 owner approval. **Target:** 30–31 Dec.
- [ ] R10.1 Verify eligible hosting/credits, PostGIS version, model memory, storage, networking and projected cost; decide architecture.
- [ ] R10.2 Build, provision, configure secrets, backup, explicit migrations; deploy private model services and backend, frontend.
- [ ] R10.3 Smoke actual production frontend/backend/auth/DB/GIS, each M01–M06 workflow and data/market workflow; media persistence restart check and provider freshness. Confirm six individual model versions/checksums/readiness, not one aggregate health check.
- [ ] R10.4 Verify security, logs, fail/degraded states, rollback/restore procedure; fix release blockers and re-verify.
- [ ] R10.5 Complete docs/README/model cards/architecture/test report, exact deployed URLs/versions, actual evidence packet and demonstration.
- [ ] R10.6 Conduct consented pilot if time permits, log feedback and real measured metrics. Prepare honest resume/LinkedIn positioning and future roadmap.

**Exit:** production verified for explicitly deployed scope; unavailable features documented; January work can move to study/interview prep.


---

# 23. Practical execution calendar, ownership and Git workflow

## 23.1 Dependency graph

```mermaid
flowchart TD
    R00[R00 Audit + scope freeze] --> R01[R01 Existing stability]
    R00 --> R04[R04 M03–M06 ML track]
    R00 --> R03[R03 Preserve crop/fertilizer]
    R01 --> R02[R02 Field + GIS]
    R01 --> R06[R06 Marketplace + communication]
    R02 --> R05[R05 Weather + mandi + proximity]
    R02 --> R03
    R02 --> R08[R08 Disease integration + polish]
    R04 --> R08
    R03 --> R08
    R05 --> R07[R07 Analytics + knowledge + admin]
    R06 --> R07
    R05 --> R08
    R04 --> R09
    R06 --> R08
    R07 --> R09[R09 Release freeze + tests]
    R08 --> R09
    R09 --> R10[R10 Deployment + verify]
```

R04 is the parallel four-model track with minimal shared code overlap. M04–M06 dataset feasibility is resolved upfront while the disease CPU pilot runs. Use historical authorized source inputs for offline training; production R05 owns source ingest/normalization. Freeze the feature schemas before integration. R02 field schema and R03 model history need a shared contract. R05 spatial listings and R06 listing workflows overlap, so run through one platform agent or serialize their shared schema/model/router work. Don't launch contradictory migrations from multiple chats.

## 23.2 Proposed daily plan (IST, aggressive and dependent on evidence)

| Date | Platform/Claude | ML/Meghna + Codex | Integration and review checkpoint |
|---|---|---|---|
| **26 Dec** | R00 fresh audit, scope/decision closure, R01 DB/browser baseline, assess R02 changes; freeze M04–M06 adapter inputs | M01/M02 artifact check; verify M03 existing preprocessing, CPU pilot/custom CNN; source/label/coverage feasibility M04–M06 and create four compact notebooks maximum | Evening: frozen contracts, safe DB, actual CPU estimate, approved datasets or explicit blockers for every model |
| **27 Dec** | R02 farm/field/GIS, R03 history; start R06 marketplace inquiry and R05 data source adapters once contracts ready; prepare M04–M06 forms | M03 baseline + feasible transfer; M04 compact regression and M05 measured-label baseline/validation; M06 series audit + chronological baselines | Evening: mapped field + crop/fertilizer history; model-by-model validation checkpoint |
| **28 Dec** | R05 weather/mandi/proximity; R06 buyer workflow; R07 analytics/admin/approved corpus; prepare M03–M06 UI/adapters | M03 final holdout + Grad-CAM; M04/M05 frozen holdouts, M06 rolling backtest/holdout; export four artifacts, run real service tests and update six-model register | Evening: inquiry/messaging real; M03–M06 inference contracts/artifacts ready; optional RAG/runtime decision |
| **29 Dec** | R08 integrate all six models and field/market histories; clean UI/a11y; R09 regression/release freeze | inference parity and actual UI/API acceptance for each model; model cards, performance and failure cases; release-blocker repairs | Evening: six-model G3 evidence + north-star journey, G4 go/no-go, scoped release commit |
| **30 Dec** | provision chosen deployment, configure PostGIS/model services/storage/frontend | verify all six artifact download/start and total CPU/RAM latency in cloud; smoke each service | deployment smoke, data/source and security checks, document issues |
| **31 Dec** | production fixes, rollback/restore check, README/demo/docs | all six actual production prediction smokes + six-model evaluation summary | G5 final acceptance, record actual metrics/pilot status and honest limitations |

This is a target calendar, not an estimate backed by inspected current files. The 26 Dec session may already be partly elapsed. On 26 Dec first estimate the remaining work by module and reset the daily scope if needed. Do not start every TARGET feature merely because it is written here. If a release blocker persists, protect 30–31 Dec for genuine deployment/verification rather than endless feature additions.

## 23.3 Ownership matrix and boundaries

| Workstream | Primary owner | Review / coordination |
|---|---|---|
| Product requirements, business decisions, scope, sources, final release | Meghna | ChatGPT technical mentor/reviewer |
| Main backend/frontend/security/GIS/marketplace/provider/analytics/admin | Claude | ChatGPT review, Meghna functional acceptance |
| ML notebooks, dataset checks, training, evaluation/Grad-CAM, artifact | Meghna + Codex | ChatGPT model decisions and results review |
| ML inference service | Codex | Claude validates frozen integration contract |
| Shared backend adapters, DB migrations, UI field history | Claude / single schema owner | Codex provides exact service contract, ChatGPT review |
| CI, deployment, production acceptance | Meghna with coding agents | owner approval/credential input; no unapproved spending or push |

**Do not edit the same shared files independently.** Keep ML track within disease service/notebooks/artifacts/tests and documented interface. Claude owns shared backend/frontend/migrations. If Codex needs changes there, provide a contract/change request for Claude or explicitly hand over file ownership. Use separate branches/worktrees only after inspecting current user changes and repository constraints; if separate branches impractical, serialized scoped commits with a lock/coordination note. Do not stash/reset dirty work without owner consent.

## 23.4 Per-task protocol

1. **Read:** task ID, related sections, current files/tests and prior log.
2. **Reconcile:** map requirements to existing code; identify actual gap, invalid assumptions and blockers.
3. **Plan:** list exact changed paths, migration/API impacts, negative cases and test commands; obtain decision for policy, destructive ops or credentials.
4. **Implement:** smallest cohesive slice, preserve working behavior, no unrelated refactors.
5. **Verify:** focused tests first, then related/regression tests; use actual DB only after safe gate. Record commands, environment, result, skip/failure details.
6. **Review:** inspect diff/contract, security/ownership, user-facing limitations and docs.
7. **Checkpoint:** scoped commit if authorized after review. Report actual Git state and no push unless explicitly requested.
8. **Handoff:** evidence, remaining defects, next task, pending user action. Update master tracker and repository roadmap/log rather than contradictory notes.

### Mandatory task report template

```markdown
## Task Rxx.y — <name>
- Status: OPEN / IN_PROGRESS / IMPLEMENTED / VERIFIED / BLOCKED / DEFERRED
- Original roadmap phase / feature ID:
- Baseline commit and branch:
- Requirements implemented:
- Files / migrations changed:
- Existing behavior preserved:
- Contract/API changes and compatibility:
- Tests run (exact commands, environment):
  - passed / failed / skipped, exact counts
- Live acceptance evidence (if applicable):
- Security, privacy and data-integrity checks:
- Known limitations, blockers, unresolved choices:
- Commit hash (if committed), working-tree state:
- Next action and responsible owner:
```

## 23.5 First task for Claude (ready-to-use briefing)

> **Scope: R00 read-only repository + product gap audit only. Do not implement, migrate, run database-mutating tests, reset the working tree, or push.** Read this master plan and the actual root roadmap, logs, manual-actions, migrations, source, test fixtures, frontend routes and ML service boundaries. Record exact Git status/HEAD, existing changes, original phase mapping and actual evidence for F01–F27. Reconcile latest Phase 04 stabilization and the historical 56-test DB blocker; identify credential/permissions requirements without exposing secrets. Provide a dependency-ordered implementation checklist, proposed changed paths and ownership, confirmed API/migration contracts, severity-ranked release blockers, owner decisions and realistic effort. Distinguish implemented from verified. Preserve M01/M02 artifacts and current contracts; no paid OpenAI/Gemini API dependency, no forced Docker, no fake features. Wait for scope confirmation before new implementation. Follow actual repository instructions.

Expected audit schema:
| Feature/work package | actual status | exact code/tests evidence | missing behavior | blockers/approval | priority | proposed paths/migrations | tests/acceptance |

## 23.6 First task for Codex (ready-to-use briefing; consolidated notebook workflow)

> **Scope: R04.1–R04.2 plus upfront dataset feasibility for M04–M06. Do not change shared migrations/backend/UI, retrain M01/M02, or recreate M03 preprocessing.** Identify actual dataset/notebook/artifact paths, respect committed split and train-only normalization, and report real label/source/coverage/compute feasibility for the three new tasks immediately. Write at most four new end-to-end notebooks (one per M03–M06), using the exact specifications in §10.3 and §10.5–10.8. For the first disease notebook, include loading existing preprocessed data, custom CNN forward/loss checks, a CPU pilot and restartable checkpointed training, validation-based feasible transfer comparison, frozen final test evaluation, Grad-CAM, artifact export and metadata as sections in the same notebook; do not run final test until selection is frozen. For M04/M05/M06, each single notebook combines data checks, split, baseline, compact model, evaluation, explainability where meaningful and export. Use a short pilot, then run only approved feasible training; no separate theory/EDA/evaluation notebooks. Meghna executes them locally and shares actual outputs at the data/validation gates; training not done in deployed runtime. Return precise blockers and notebook execution order, never fabricated data or a model-progress claim. Engineering work continues through Claude while the four compact notebooks run. All six models are required for the full December release. Technical theory study deferred to consolidated guide.

## 23.7 Safe Git and local commands (starting points, verify paths)

PowerShell read-only inspection:

```powershell
Set-Location 'D:\projects-personal\krishinect-smart-agriculture-platform'
git status --short --branch
git rev-parse HEAD
git log -8 --oneline
git diff --stat
git diff --cached --stat
git ls-files
```

Use project venv/dependency commands documented in the repo; don't reinstall everything automatically. Start test commands only after reviewing actual scripts/fixtures. Historical database-independent suites include `backend/security_tests`, frontend package scripts for test/lint/build, separate ML-service tests. Validate actual script names in `package.json`. Use targeted pytest for service and feature changes; run complete suites at release gate. For the disposable DB suite follow §19.2 exactly after verifying current fixture rules and approved URL.

Before any commit: inspect `git diff`, review intended explicit files, use `git diff --cached --check` after staging only reviewed changes; keep generated caches/raw data/secrets/uploads out of Git. No blanket `git add .` on dirty checkout, no destructive clean/reset, no amend/rebase of user work, no force-push. Push only when Meghna explicitly authorizes.

---

# 24. Release checklist, risk register and open decisions

## 24.1 Master checklist (update after evidence, not on code generation)

### Product and foundation
- [ ] R00 actual repo matrix and frozen scope approved.
- [ ] R01 historical verification blockers closed; migrations + real DB tests pass.
- [ ] Auth session/roles/owner scoping and production configuration verified.
- [ ] Farmer/buyer dashboards with actual persisted activity.
- [ ] Responsive browser and accessibility for core journeys.

### Farm and GIS
- [ ] Multiple farms/fields, editable validated polygon, true server area.
- [ ] Crop-cycle/soil/history with owner scope; archival/revision policy.
- [ ] Field-linked crop/fertilizer and geotagged disease records.
- [ ] Field weather location, nearby mandis and public marketplace discovery.
- [ ] Spatial index, geometry/area/distance/query/authorization tests.
- [ ] Private exact coordinates and private-media isolation.

### Machine learning (all six REQUIRED)
- [ ] M01/M02 artifact/version/contract/evaluation evidence preserved and actual integration verified.
- [ ] M03 manifest and split integrity confirmed.
- [ ] Custom CNN baseline and feasible transfer comparison or actual limitation documented.
- [ ] Frozen held-out evaluation and uncertainty/limitations.
- [ ] Grad-CAM sanity check, artifact checksum, inference service and real test.
- [ ] Real platform image request, display, saved observation/timeline, safe image handling.
- [ ] Model cards and measured CPU/runtime evidence.
- [ ] M04 approved yield target/granularity, leakage-safe split, regression evaluation, real inference, valid scope/units and field-linked UI.
- [ ] M05 approved observed irrigation labels, validated feature availability, grouped/time holdout, uncertainty/guardrail checks and real inference + field history.
- [ ] M06 verified dated historical series, no future feature leakage, rolling-origin comparison and final time holdout, correct forecast horizon/interval UI and real inference.
- [ ] Four or fewer new end-to-end notebooks; no repeated M01/M02 or M03 dataset work; all six artifact cards, APIs, regression tests and production smokes separately recorded.

### Market and communication
- [ ] Approved weather source, live or clearly disabled/stale handling.
- [ ] Approved historical/live mandi source/import, provenance and date/unit consistency.
- [ ] Farmer listing lifecycle, media upload and public/private access.
- [ ] Buyer search/filters/radius and genuine request workflow.
- [ ] Participant messaging, notification atomicity, paging/read/unread.
- [ ] Optional reservation/order/favorites/reviews only if approved and verified.
- [ ] No real payment claim or unbacked sales/revenue counters.

### Intelligence and operations
- [ ] Owner-scoped actual analytic metrics and charts.
- [ ] Approved admin minimum/role guards, moderation/audit if selected.
- [ ] Approved cited corpus and retrieval evaluation if Knowledge Hub in scope.
- [ ] Local grounded generation verified or honestly labeled as cited search.
- [ ] No unlicensed data or paid proprietary core API reliance introduced.

### Release and documentation
- [ ] Relevant current test matrix pass; actual counts/skips/failures documented.
- [ ] Complete live two-role north-star workflow and security/failure cases.
- [ ] Build/CI, branch and reviewed scoped commits; owner go/no-go and push decision.
- [ ] Hosting/cost/postgis/model CPU+RAM/storage/provider decisions verified.
- [ ] Production deployment migrations, service health, media persistence, source state, backups/restore, logs and rollback.
- [ ] Actual production smoke and exact release URL/commit/model versions.
- [ ] README, architecture, setup, model cards, tests, limitations, demonstration.
- [ ] Real user validation/feedback/metrics only if performed; resume and LinkedIn truthful.
- [ ] Deferred roadmap captured before transition to January placement prep.

## 24.2 Risk register

| Risk | Severity | Trigger / mitigation | Owner |
|---|---|---|---|
| Historical DB credential blocker | Critical | dedicated target unavailable; R00/R01 first work, escalate owner credentials, no unsafe fallback | Meghna + Claude |
| Dirty repo / conflicting agent changes | Critical | many existing modifications or shared migrations; read-only audit, scope ownership and reviewed commits | Claude + Codex |
| Four-day feature window | High | six-model scope is mandatory; compact notebooks and bounded baselines, parallel platform track; explicitly defer only approved non-MUST TARGET features; escalate infeasible dates/model blockers | Meghna |
| M04–M06 dataset or label unavailable | Critical | identify on 26 Dec; verify usable actual source/rights, units, availability/label and split; narrow supported coverage where defensible; no invented datasets or rule-only ML substitution | ML track + Meghna |
| CPU training/weak real-world generalization | High | estimate time after pilot, lightweight baseline, preserve split, honest OOD limits; no fake metrics | ML track |
| Weather/mandi licensing/coverage/API quota | High | verify source rights before enablement; labeled historical/stale/unavailable, do not simulate | platform + owner |
| Geolocation privacy | Critical | public response reveals field/home; coarse consented location separate, negative tests | platform |
| Cross-owner access / oversell | Critical | check every object query/state machine and concurrency; do not implement real reservation until approved | platform |
| Deployment memory/cost/free-tier constraints | High | benchmark total processes, avoid expensive local LLM, verify student credits/expiry/quota, persistent media | deployment |
| Windows test/browser socket limitation | Medium/high | reproduce isolated Linux CI, document exact environments and remaining blockers | platform |
| Overfit or misleading ML/analytics claims | High | frozen held-out eval, model card, actual source/metric evidence; no invented users | Meghna + reviewer |
| Unsupported RAG/unsafe agriculture advice | High | approved corpus, retrieval/citation eval, fail closed, no unsupported dosage; generation optional | platform |
| Missing production persistence | Critical | test DB migration, media after restart, backup/restore; no ephemeral permanent data | deployment |
| Secrets/data in Git | Critical | review staged paths, scan, external configuration, rotate if exposed | all |

## 24.3 Decision register (resolve in R00 unless noted)

| ID | Decision | Recommended default (not approved unless marked) | Approval / impact |
|---|---|---|---|
| DEC-01 | R1 MUST/TARGET/R2 freeze | M01–M06 mandatory (owner-confirmed); use §3 matrix for other policy defaults | Meghna; scope gate |
| DEC-02 | Farm/field schema | reuse existing map model, add normalized fields only if needed, retain legacy compatibility | platform/schema review |
| DEC-03 | Field archive/history deletion | archive with retained owner history; separate privacy deletion | Meghna; migration/API |
| DEC-04 | Listing public geolocation | explicit coarse public location separate from private field geometry | Meghna; privacy |
| DEC-05 | Purchase/inquiry semantics | persisted no-money inquiry MUST, reservation only if approved | Meghna; business logic |
| DEC-06 | Orders, payment, KYC, ratings | payment/escrow/verified reviews deferred to R2; no real transactions claimed | Meghna |
| DEC-07 | Weather and mandi source/rights | verified authorized source, dated provenance/clear disabled states | Meghna; provider access |
| DEC-08 | Map tile/geocoder provider | use compliant attribution, quotas and rights; verify actual production use | Meghna; provider |
| DEC-09 | Storage | validated media on durable storage, separate private/public; define temporary/orphan retention | Meghna; deployment |
| DEC-10 | Email and external notifications | in-app essential, enable actual authorized SMTP only; no fake delivery | Meghna; credentials |
| DEC-11 | Knowledge Hub | curated cited retrieval first; local generation only if time/evaluation/compute allow | Meghna; R1 TARGET |
| DEC-12 | Admin scope | secure minimal platform operations, no broad private-data browsing | Meghna; moderation |
| DEC-13 | Disease model | custom CNN baseline then feasible transfer comparison; selection by validation and deployability | already agreed approach; actual architecture after eval |
| DEC-14 | M01/M02 preservation | no unnecessary retraining/contract change | established |
| DEC-15 | Core LLM/API/Docker constraints | no OpenAI/Gemini core APIs; Docker not default local; modular inference | established |
| DEC-16 | Isolated database mutation | dedicated disposable DB + process-local safety gates | established |
| DEC-17 | Deployment option/budget | aim zero/low cash with verified eligibility and cost guard; no paid commitment without approval | 30 Dec/latest pre-deploy |
| DEC-18 | Model quality/latency threshold | set based on validation pilot before final held-out evaluation | ML gate D2 |
| DEC-19 | Analytics/event privacy | collect minimal consent-safe actual events only | Meghna; pilot |
| DEC-20 | Release / push authorization | explicit owner signoff; no unreviewed scope change or push | G4/G5 |
| DEC-21 | Six-model scope and compressed workflow | M01–M06 mandatory, reuse previous work, ≤4 new consolidated notebooks; no stage-per-notebook | owner-confirmed |
| DEC-22 | M04–M06 datasets/targets | verified lawful source, actual labels/granularity, availability and split policy; exact candidates finalized at R00 | pending evidence, not permission to drop models |

## 24.4 What happens after December

- Conduct actual user discovery: farmers, buyers, extension advisers, market operators. Validate usability, local language, trust, data availability, willingness to use; do not overstate commercial traction.
- Improve model field generalization with properly consented, labeled and split external datasets; validation across crops/lighting/backgrounds and geographic shifts.
- Improve the six released models over time rather than deferring M04–M06: expand yield regional/crop/season coverage and field validation; increase irrigation measured-label and crop-stage coverage; extend mandi series and update rolling backtests. Advanced evapotranspiration, field-sensor integration and richer forecasts require independent data/evidence. Weather intelligence uses approved source accuracy and domain-validated hazard rules; no pseudo-forecast model without data.
- Extend procurement with transactional inventory, fulfillment/disputes, approved payments and verified reviews only with legal/security/product review.
- Regional languages, low-bandwidth design/full offline sync with conflict resolution, optional mobile app, geospatial layers/remote sensing/IoT where feasible.
- Add supported crop calendars, agronomist recommendations, verification of farm/buyer profiles with consent and clear trust levels; don't claim verification from profile completion.
- Improve availability, monitoring, backup automation, cost, scale/security and data governance based on real pilot evidence.
- Maintain January learning agenda; add only prioritized post-release product enhancements without derailing DSA/placement preparation.

---

# 25. Sources, evidence and document governance

## 25.1 Source register

This specification consolidates the previous project context, not live repository inspection.

| Source | Date / scope | Use |
|---|---|---|
| Saved file: Pasted text(1).txt — *KrishiNect — Complete Project Handover & Technical Context* | 11 Dec 2026 | product vision, existing architecture, development constraints, M01/M02 model details/artifact, M03 approach, Git/testing rules |
| Saved file: Pasted text(2).txt — *KRISHINECT — COMPLETE PROJECT STATUS AUDIT* | 11 Dec 2026 | historical detailed status inventory, testing gaps and phase priorities |
| Saved file: Pasted text(3).txt — *KrishiNect repository audit* | 11 Dec 2026, read-only audit | exact historical git/path/router/schema evidence, GIS/weather/mandi/marketplace gaps, isolated DB gate, original roadmap references |
| Later stabilization and Phase 04 conversations | 12–13 Dec 2026 | superseding historical verification totals, test DB version, auth/lifecycle and Phase 04 unresolved DB/browser verification |
| KrishiNect ML development conversation | 16 Dec 2026 | completed PlantVillage preprocessing, dataset integrity, manifest and loaders; no final disease model confirmed |
| Career/project planning and GIS-scope discussions | 20–26 Dec 2026 | flagship/startup positioning, parallel work, GIS functional scope, target dates, verified first two ML models |
| Current planning conversation | 26 Dec 2026 | request for extensive practical phase-based product development plan |
| Owner scope/workflow confirmation | 26 Dec 2026 | all six M01–M06 modules mandatory; minimize new notebooks and avoid stage-per-notebook workflow |

Where source dates/status conflict, latest explicit evidence takes precedence, but actual current repo/test results are authoritative. Exact historical details such as commits, paths, versions, evaluation results and test counts require re-verification before representing them as current. No official external provider terms, dataset licensing or cloud plans were verified for this planning artifact; verify them when selecting or deploying.

## 25.2 Keeping this document alive

- Store this as a standalone master plan; after R00 decide whether to place it in the repository docs and reconcile with root roadmap (never duplicate conflicting sources of truth).
- Update decision register and feature matrix when owner decides a policy; maintain change log.
- Update phase/task status only with linked or referenced evidence, exact commit/test report and date.
- Repository implementation log remains factual history; this plan specifies target product and dependencies.
- Before a release, archive a snapshot and create actual deployment/evaluation evidence packet.
- Link verified docs/model cards and CI report in the public README, not private credentials or user data.

**Change log**

| Version | Date | Change |
|---|---|---|
| 1.0 | 26 Dec 2026 | consolidated recovered context, exhaustive product/technical requirements, R00–R10 dependency-ordered release execution, calendar, acceptance gates and future scope. Priorities/policy proposals require R00 decision; no repository change or fresh runtime verification performed. |
| 2.0 FINAL | 26 Dec 2026 | owner-confirmed all six ML modules MUST; M04–M06 detailed specifications, data/eval/contract/UI gates, compressed maximum four new primary notebooks, dependency graph, milestones and deployment checks updated; original remaining platform scope preserved. Actual dataset availability/model quality/deployment feasibility still requires evidence. |

**First action:** Run R00 read-only audit with Claude and R04.1 M03 manifest reconciliation plus M04–M06 source/label feasibility with Codex in parallel. Freeze six-model contracts, confirm the safe database connection, and use one consolidated disease notebook to start the CNN baseline. Do not skip straight to new feature coding.

**End of KrishiNect Product Development Master Plan.**
