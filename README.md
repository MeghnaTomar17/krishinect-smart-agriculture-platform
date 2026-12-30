<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="frontend/public/brand/logo-dark.svg" />
    <img src="frontend/public/brand/logo-light.svg" alt="KrishiNect" width="340" />
  </picture>

  <h1>KrishiNect</h1>
  <p><strong>Rooted in nature. Driven by intelligence.</strong></p>
  <p>Smart agriculture · Geospatial intelligence · Agricultural commerce</p>

  <a href="https://github.com/MeghnaTomar17/krishinect-smart-agriculture-platform/actions/workflows/release-ci.yml"><img src="https://github.com/MeghnaTomar17/krishinect-smart-agriculture-platform/actions/workflows/release-ci.yml/badge.svg?branch=main" alt="Release CI status" /></a>
  <a href="https://github.com/MeghnaTomar17/krishinect-smart-agriculture-platform/actions/runs/52698026174">Verified release CI</a>
  · <a href="#engineering-at-a-glance">Engineering metrics</a>
  · <a href="#getting-started">Getting started</a>
  · <a href="#release-status">Release status</a>
</div>

## Overview

KrishiNect is a full-stack agricultural intelligence and decision-support platform that connects field-level records, data-driven agricultural recommendations, weather, official market observations and farmer–buyer commerce in one role-aware workspace.

The project began as a hackathon idea in my first year of college and evolved into a substantially broader engineering project: geospatial field management, six independent intelligence services, a secure application backend, a responsive product interface and an auditable data-ingestion pipeline. I am building it as a non-commercial student portfolio project to explore how software engineering, GIS and applied machine learning can support agricultural decisions responsibly.

**Current status:** integrated private development candidate verified locally, source-only Linux CI green. Public deployment, vulnerability review and artifact-specific hosted-use permissions remain separate release gates. KrishiNect does not currently have a verified public deployment URL.

## Engineering at a glance

| Engineering metric | Verified checkpoint |
| --- | ---: |
| Application source code | 28,537 physical lines |
| Application source files | 314 |
| Backend REST operations | 132 |
| Inference service operations | 26 |
| Frontend named route patterns | 35 |
| Independent agricultural intelligence services | 6 |
| ORM application tables | 31 |
| Alembic migrations | 14 |
| Distinct passing automated CI tests (latest verified CI) | 588 |
| Git commits reachable from the measured revision | 40 |

Source and Git inventory measured at [`63edc90`](https://github.com/MeghnaTomar17/krishinect-smart-agriculture-platform/commit/63edc906a167b45804ab3e5dfac079510eb131d1), 29 December 2026 IST. Test count updated from successful [CI run 52698026174](https://github.com/MeghnaTomar17/krishinect-smart-agriculture-platform/actions/runs/52698026174) at `f9a1946`, 30 December 2026 IST. Source inventory: 12,486 backend Python lines, 10,499 frontend TS/JS/CSS lines and 5,552 ML service Python lines. Physical lines include comments and blanks; tests, notebooks, migrations, generated outputs, dependencies and datasets are excluded. Endpoint counts include explicitly declared health/metadata operations, not framework-generated OpenAPI routes. Route count excludes the catch-all 404. These are engineering counts, not user or impact statistics.

## Product capabilities

| Workspace | Capabilities |
| --- | --- |
| Farmer | Map farms and fields, maintain crop cycles and soil records, use field-associated intelligence, view weather and mandi observations, publish produce and manage inquiries. |
| Buyer | Discover and compare active listings, save favourites, submit inquiries, communicate with farmers and monitor activity. |
| Administrator | Review accounts, moderate listings and reports, manage approved knowledge and market data, inspect audit events and synchronization status. |
| Public visitor | Explore the product, discover available marketplace listings, access the privacy policy and register for the appropriate role. |

### Geospatial field intelligence

- Interactive Leaflet maps, polygon-based field boundaries, PostGIS area calculation and owner-scoped spatial queries.
- Revision-aware boundary edits with stale-write rejection; crop cycles, soil readings, field activity and historical revisions.
- Field-linked intelligence records and geotagged disease observations with marker popups, filtering and automatic viewport fitting.
- Explicit map-preview consent and map-provider attribution. Coordinates are not inferred or fabricated when unavailable.

### Agriculture, markets and knowledge

- Six agricultural intelligence modules, including crop and fertilizer classification, plant image classification with Grad-CAM, regional yield references, next-day measured soil moisture references and historical market intelligence.
- Field-specific weather with a seven-day Open-Meteo forecast, dated source information and rule-based planning notes.
- Official AGMARKNET mandi observations, commodity/geographic filters, historical charts and nearby-market discovery for supported pilot coordinates.
- Marketplace listing lifecycle, image uploads, inquiries, favourites, participant-scoped messaging and notifications.
- Curated Agricultural Knowledge Hub with source-linked original summaries and evidence-aware retrieval rather than unsupported generated answers.

The Living Terrain interface uses forest green, ivory and sprout accents, an original contour-K mark, editorial typography, responsive role-based navigation and lazy-loaded feature routes. See the [brand identity](docs/engineering/BRAND_IDENTITY.md) and [frontend design master](docs/engineering/FRONTEND_DESIGN_AND_UX_MASTER.md).

## Agricultural intelligence portfolio

The six service implementations are not six interchangeable trained ML models. Four selected trained candidates, one explicitly deterministic persistence baseline and one historical-intelligence service are retained with different scientific and release limitations.

| Module | Selected approach | Held-out result | Supported interpretation |
| --- | --- | --- | --- |
| [M01 · Crop recommendation](ml-services/crop-recommendation/research/final_evaluation.md) | Extra Trees classifier | 99.70% accuracy; macro-F1 99.70%; n=330 | 22-class structured crop benchmark; not validated individual field advice. |
| [M02 · Fertilizer recommendation](ml-services/fertilizer-recommendation/MODEL_CARD.md) | Extra Trees + preprocessing pipeline | 95.46% accuracy; macro-F1 97.12%; n=903 | 19 fertilizer categories, not fertilizer quantities or prescriptions. |
| [M03 · Plant disease detection](ml-services/disease-detection/reports/M03_MODEL_CARD.md) | Custom PyTorch CNN, 427,174 trainable parameters | 98.54% accuracy; macro-F1 98.11%; n=7,860 | 38 controlled PlantVillage crop/disease combinations; Grad-CAM shows model attention, not validated lesion localization. |
| [M04 · Regional yield estimation](ml-services/yield-prediction/reports/MODEL_CARD.md) | Random Forest regressor | R² 0.9494; MAE 0.6065; RMSE 1.9387 t/ha; n=16,762 | Historical district/crop/season reference, not individual-farm or current-season prediction. |
| [M05 · Soil moisture estimation](ml-services/irrigation-engine/reports/MODEL_CARD.md) | Untrained persistence baseline | R² 0.9521; MAE 0.3815; RMSE 0.7336 percentage points; n=537 | Next-day measured volumetric moisture at 50 cm, one monitored Karnataka site; not irrigation quantity or dosage. |
| [M06 · Historical market intelligence](ml-services/price-forecasting/reports/M06_V21_FINAL_QUALIFICATION.md) | Dated historical exploration; last-observed research baseline | 0/3 predictive horizons qualified | Historical-only private research; predictive forecast unavailable by design. |

### Model engineering and scientific integrity

Model selection and packaging use frozen splits, validation-driven comparison, artifact manifests, integrity checks and inference contracts. The disease CNN resumed training from its existing checkpoint and was selected against a limited transfer-learning comparison. Its reported test metrics apply to controlled benchmark images only. The yield model uses historical information rather than realized target-year production. The soil-moisture experiments retained persistence after trained challengers failed predefined qualification gates.

For M06, the V2.1 experiment evaluated nine approaches across three horizons (7, 14 and 28 days), completing 72 scheduled trained-model fits. Source reconciliation qualified the frozen historical cohort; validation selected last observed for all horizons. The separate 2025 holdout produced MASE values of 1.4176, 1.7912 and 2.4252. All exceeded the frozen acceptance threshold of 1, so no forecast artifact was promoted. Historical observed mandi prices must not be confused with predicted future prices.

All reported metrics belong to their documented datasets and frozen evaluation protocols. They are not evidence of prospective farm-level generalization, guaranteed yield improvement or calibrated probabilities. Local inference acceptance does not establish public hosting rights. Model weights, raw datasets and restricted research outputs are deliberately not distributed with this repository.

## Operational mandi data engineering

The operational price pipeline is independent of M06 forecasting research. It combines official CSV ingestion, provider adapters, bounded retrieval, geographic partitioning, snapshot reconciliation and idempotent transactional upserts.

| Accepted operational evidence | Result |
| --- | ---: |
| Official observations preserved from 28 December 2026 | 16,200 |
| New observations retrieved for 29 December 2026 | 14,141 |
| Total verified official observations in development | 30,341 |
| Accepted live India API requests | 171 |
| State/UT coverage of the 29 December snapshot | 27 |
| Distinct state/district reporting identities in that snapshot | 477 |
| Commodity taxonomy entries after publication | 283 |
| Duplicate observation identity groups | 0 |
| Idempotent replay of the new snapshot | 14,141 unchanged |
| Approved Knowledge Hub resources / indexed passages | 35 / 55 |

The complete India API snapshot passed live acceptance against a disposable PostgreSQL/PostGIS database. Retrieval reconciled overflow partitions against source counts and version metadata despite the provider's 1,000-record response cap. The accepted snapshot was later imported into the normal development database from retained verified evidence, without repeating network retrieval. Existing official observations and five unverified legacy rows were preserved; the latter are not counted as official prices.

Provider-specific cooldowns, rate limits, maximum request/row bounds, version consistency, validation, concurrency protection and audit evidence remain enforced. A single external 20:00 IST scheduler and administrator trigger are implemented; scheduled production synchronization is **not activated**. Official API and manual CSV fallback remain available configuration paths, and nearby-location coverage is intentionally limited. All data counts are dated acceptance evidence, not a live counter.

See [India API qualification and live acceptance](docs/engineering/MANDI_SECONDARY_PROVIDER_QUALIFICATION.md), [daily synchronization implementation](docs/engineering/MANDI_DAILY_SYNC_IMPLEMENTATION.md) and [catalogue expansion](docs/engineering/KNOWLEDGE_CATALOGUE_EXPANSION.md).

## System architecture

```mermaid
flowchart LR
    U[Farmer / Buyer / Admin / Visitor] --> WEB[React + TypeScript]
    WEB -->|Same-origin REST| API[FastAPI gateway]
    WEB -. Map preview .-> OSM[OpenStreetMap]
    API --> DB[(PostgreSQL + PostGIS)]
    API --> M1[M01 Crop]
    API --> M2[M02 Fertilizer]
    API --> M3[M03 Disease + Grad-CAM]
    API --> M4[M04 Historical yield]
    API --> M5[M05 Moisture baseline]
    API --> M6[M06 Historical market]
    API --> WX[Open-Meteo]
    API --> AUTH[Google OIDC / SMTP]
    API --> MARKET[AGMARKNET / India API]
    JOB[Single external sync job] --> API
```

This diagram represents application boundaries and optional configured integrations in the private local candidate, not a deployed public topology. Browser clients interact with the backend gateway instead of directly invoking inference services. PostgreSQL owns application state and spatial data; inference services independently validate input and artifact integrity. External providers are enabled only where configured and authorized.

### Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 18, TypeScript, Vite, React Router, Leaflet / React-Leaflet, Axios |
| API and domain logic | Python, FastAPI, Pydantic, Uvicorn, HTTPX, SQLAlchemy async |
| Persistence and GIS | PostgreSQL, PostGIS, Alembic, asyncpg, GeoAlchemy2, Shapely |
| ML/DL and evaluation | scikit-learn, PyTorch, TorchVision, NumPy, pandas, SHAP, LightGBM and XGBoost research |
| Identity and integrations | bcrypt, JWT, cookie-based refresh rotation, Google OpenID Connect, SMTP STARTTLS, Open-Meteo, AGMARKNET/India API |
| Engineering and release | pytest, Vitest, Testing Library, ESLint, TypeScript checks, GitHub Actions, Docker, Nginx |

### Local service topology

| Service | Loopback port | Readiness / inspection |
| --- | ---: | --- |
| React/Vite frontend | 5173 | UI and same-origin `/api` proxy |
| FastAPI gateway | 8000 | `/health`, `/ready`, `/api/docs` |
| M01 crop | 8001 | `/health/ready` |
| M02 fertilizer | 8002 | `/health` |
| M03 disease | 8003 | `/health/ready` |
| M04 yield | 8004 | `/health/ready` |
| M05 moisture | 8005 | `/health/ready` |
| M06 historical prices | 8006 | `/metadata`; forecast readiness 503 expected |
| PostgreSQL/PostGIS | 5432 | External local database; separate from disposable test DB |

The unified private setup contains eight application processes and a separate database. The production Compose proposal is intentionally narrower: backend and web by default, an optional authorized M05 container, and an independently provisioned private database and HTTPS ingress. It is not an eight-container public deployment.

## Repository structure

```text
krishinect-smart-agriculture-platform/
├── backend/                 # FastAPI gateway, domain logic, migrations and tests
│   ├── app/                 # Routers, models, schemas, repositories and services
│   ├── alembic/             # Versioned database migrations
│   ├── knowledge/           # Reviewed source-linked resource catalogues
│   ├── security_tests/      # Database-independent security regressions
│   └── tests/               # Isolated database integration tests
├── frontend/                # React application and original brand assets
│   ├── src/                 # Feature views, routes, components and tests
│   └── public/              # Distributable static brand assets
├── ml-services/             # Standalone intelligence modules and research records
│   ├── crop-recommendation/
│   ├── fertilizer-recommendation/
│   ├── disease-detection/
│   ├── yield-prediction/
│   ├── irrigation-engine/
│   └── price-forecasting/
├── infrastructure/          # Local Compose and private production skeleton
├── scripts/                 # Guarded verification, startup and data operations
├── docs/                    # Engineering contracts, evidence and handoff
└── .github/workflows/       # Release CI
```

## Getting started

### Prerequisites

- Git; Python 3.12.10 for the backend; Node.js 24 and npm for frontend tooling (the verified CI uses Node 24.17.0).
- A separately provisioned local PostgreSQL/PostGIS database. The current accepted local environment uses PostgreSQL 18.4 / PostGIS 3.6.2; CI verifies the corresponding release families.
- For the full private research stack only: authorized original model artifacts and each module's serialization-compatible environment. Follow its own setup guide, not a shared unconstrained ML installation.

A source checkout supports platform development and automated CI. It does **not** contain the owner's private database records, provider credentials, raw datasets or trained model binaries. The steps below are for a fresh, explicitly authorized local development database, never for production or the disposable integration database.

### 1. Install dependencies

Example commands for PowerShell, from a new checkout:

```powershell
git clone https://github.com/MeghnaTomar17/krishinect-smart-agriculture-platform.git
Set-Location krishinect-smart-agriculture-platform

py -3.12 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt -c backend/requirements-release-constraints.txt
& .\.venv\Scripts\python.exe -m pip check

Push-Location frontend
npm ci
Pop-Location
```

### 2. Configure the local application

Create local configuration files only if absent:

```powershell
if (-not (Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
if (-not (Test-Path frontend/.env)) { Copy-Item frontend/.env.example frontend/.env }
```

Edit `backend/.env` privately. Set the following values to match the new authorized local database and loopback application origin. Do not use checked-in example passwords or JWT values, and never commit real secrets.

| Setting | Local development guidance |
| --- | --- |
| `APP_ENV` | `development` |
| `DATABASE_URL` | Actual authorized local PostGIS target, `postgresql+asyncpg` driver |
| `JWT_SECRET_KEY` | Unique cryptographically random secret, at least 32 characters |
| `FRONTEND_BASE_URL` | `http://127.0.0.1:5173` |
| `CORS_ORIGINS` | JSON array containing `http://127.0.0.1:5173` |
| `AUTH_COOKIE_SECURE` | `false` for local HTTP only; production requires HTTPS and secure cookies |
| `EMAIL_PROVIDER`, `WEATHER_PROVIDER` | Initially disabled; enable approved configurations separately |
| `GOOGLE_OAUTH_ENABLED`, `MANDI_SYNC_ENABLED` | Initially `false` |
| `VITE_API_URL` (frontend) | Empty: use the same-origin `/api` proxy |

Registration and email verification require an authorized configured mail delivery mechanism; a source-only start with providers disabled is not equivalent to full authentication acceptance. Google OAuth is optional and requires a dedicated configured Web client; the private local callback is `http://127.0.0.1:5173/api/v1/auth/google/callback`. See [authentication operations](docs/engineering/AUTHENTICATION_AND_GOOGLE_OAUTH_COMPLETION.md).

### 3. Initialize the database explicitly

Provision a fresh local development database out of band with an authorized role, then verify the actual server, database and role match the intended configuration before any migrations. PostgreSQL must permit the required PostGIS extension. Back up existing data and obtain explicit approval before upgrading an existing database. Do not reuse the disposable integration target for this step.

Only after these checks, use the backend virtual environment and run Alembic from `backend/`:

```powershell
Push-Location backend
& ..\.venv\Scripts\python.exe -m alembic current
# Only for the confirmed, authorized development target:
& ..\.venv\Scripts\python.exe -m alembic upgrade head
& ..\.venv\Scripts\python.exe -m app.database.seed --categories
Pop-Location
```

Expected migration head at the recorded checkpoint: `014_google_oidc`. Startup does not automatically migrate or seed data. Do not import synthetic mandi data as official observations or copy another environment's account/session records. Knowledge and official price publication are separate reviewed ingestion operations.

### 4. Start the application locally

Start the backend and frontend in separate terminals, from the repository root:

```powershell
# Terminal A
Set-Location backend
& ..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
# Terminal B
Set-Location frontend
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). Verify the backend at [http://127.0.0.1:8000/ready](http://127.0.0.1:8000/ready) and explore the OpenAPI documentation at [http://127.0.0.1:8000/api/docs](http://127.0.0.1:8000/api/docs). Intelligence or provider features without authorized services/artifacts should report unavailable rather than fabricated results.

For an already provisioned, authorized private full-stack candidate, the [integrated startup and reconciliation guide](docs/engineering/LOCAL_INTEGRATED_RELEASE_CANDIDATE.md) documents the owner-specific `scripts/start_local_release_candidate.py` runner, artifact checks, isolated environments, provider prompts and loopback health checks. It expects the approved local data and artifacts to already exist and is not a fresh-install script.

## Testing and quality gates

[Release CI run 52698026174](https://github.com/MeghnaTomar17/krishinect-smart-agriculture-platform/actions/runs/52698026174) succeeded on `f9a1946`. All four jobs passed; the pinned CI inventory was 588 tests. Earlier baseline run 52582471921 passed 585 tests.

| Verification | Distinct passing cases / result |
| --- | ---: |
| Backend security | 320 |
| PostgreSQL/PostGIS integration | 104 |
| Frontend | 164 |
| **Total CI test inventory** | **588** |
| TypeScript, ESLint and production frontend build | Passed |
| Source-only backend and web Docker image builds | Passed |

The [second container scan](https://github.com/MeghnaTomar17/krishinect-smart-agriculture-platform/actions/runs/52702781329) cleared all critical, Python and web findings. The strict gate remains failed for 69 Debian HIGH occurrences (21 CVEs). See the [release image security checkpoint](docs/engineering/RELEASE_IMAGE_SECURITY_CHECKPOINT.md) for remaining runtime validation and owner-reviewed acceptance.

The CI count excludes earlier repeated runs, historical standalone ML tests and manual smoke checks. Integration tests use a separate disposable PostGIS instance with actual-server identity and mutation guards. Do not point pytest at a regular development or production database.

Run database-independent security checks and frontend verification using the configured environment:

```powershell
# Repository root; test-only environment established by the checked-in runner
& .\.venv\Scripts\python.exe -B .\scripts\ci_backend.py security

Push-Location frontend
npm test
npm run lint
npm run build
Pop-Location
```

For local database-backed testing, follow the [disposable database setup](docs/engineering/DISPOSABLE_POSTGIS_TEST_SETUP.md) and the [current guarded integration script](scripts/verify_disposable_integration.ps1). The older provisioning guide includes historical version references; the current local runner verifies the explicitly authorized PostgreSQL 18.4 / PostGIS 3.6.2 disposable target on port 55433 and migration head before mutations. The hosted integration runner deliberately refuses execution outside GitHub-hosted Linux CI. Never bypass these protections to make a test pass.

Local private browser acceptance includes owner-confirmed farmer, buyer and administrator workflows, session persistence, Google Farmer onboarding, SMTP email delivery and recovery, maps, core intelligence, market discovery and field-linked history. Detailed case-by-case production/browser accessibility and provider activation remain separate acceptance concerns; see the [consolidated acceptance plan](docs/engineering/FINAL_CONSOLIDATED_ACCEPTANCE_PLAN.md).

## Security and data governance

- Role- and resource-level server authorization; frontend navigation is not a security boundary.
- bcrypt password verification, rotating HttpOnly refresh cookies, session revocation, replay protection and coordinated refresh during React initialization. Email verification and recovery enforce single-use action-token lifecycles and generic account responses.
- Explicit Google identity verification and account-linking safeguards; no public administrator onboarding through Google.
- Validated uploads, bounded requests, stable pagination, checked geometry, revision conflicts, participant ownership and transaction boundaries.
- Source/version metadata, auditable import results, provider cooldowns, strict deduplication and preservation of historical observations.
- No real credentials, private uploads, authentication tokens, database backups, raw research datasets, trained model artifacts or temporary runtime output should be committed. Model checksums establish artifact integrity, not scientific validity or usage rights.

The public privacy policy is implemented at `/privacy` in the application. Public HTTPS access and final absolute canonical URL remain to be validated during deployment. The project uses source-specific attribution rather than claiming that all data and derived artifacts share one licence.

## Release status

| Area | Status at 30 December 2026 |
| --- | --- |
| Integrated private local application | Owner-confirmed functional acceptance |
| Database migration and reviewed catalogue publication | Verified on development; disposable fixtures excluded |
| India API automatic synchronization implementation | Live disposable acceptance passed; production scheduler off |
| Source-only GitHub CI and Docker builds | Passed |
| Production vulnerability screening and image packaging | Rescan: 69 HIGH / 0 CRITICAL, Python and web findings cleared; Debian residual review pending |
| Azure production infrastructure, domain/HTTPS, backup/restore rehearsal | Pending |
| Public provider activation and restricted ML artifact delivery | Separate approval and verification required |
| M06 predictive forecasts | Not qualified; remain unavailable |
| Public deployment | Not yet released |

Production is deliberately separate from local development: reviewed source-only images, private PostGIS, a separately configured HTTPS ingress, controlled secrets and approved providers. Production defaults keep restricted intelligence services unavailable. M01/M02/M04 hosted-use rights remain unresolved; M03 attribution/share-alike and hosted-use approval are pending; the optional M05 persistence profile requires explicit artifact approval; M06 historical payload distribution remains restricted and predictive qualification failed. See the [production release preparation guide](infrastructure/production/README.md) for current scope, deployment gates and rollback requirements. The older local Compose file is a scaffold, not the production architecture.

## Documentation

| Document | Purpose |
| --- | --- |
| [Product Development Master](KrishiNect_Product_Development_Master_FINAL.md) | Complete product scope and feature roadmap |
| [Execution plan](docs/engineering/EXECUTION_PLAN.md) | Work packages and qualification gates |
| [Development handoff](docs/engineering/DEVELOPMENT_HANDOFF.md) | Detailed engineering context and checkpoint history |
| [Final task register](docs/engineering/FINAL_REMAINING_TASK_REGISTER.md) | Remaining release work and acceptance evidence |
| [Integrated local candidate](docs/engineering/LOCAL_INTEGRATED_RELEASE_CANDIDATE.md) | Guarded setup, database reconciliation and startup evidence |
| [Frontend and UX design master](docs/engineering/FRONTEND_DESIGN_AND_UX_MASTER.md) | Living Terrain product design and accessibility requirements |
| [Production preparation](infrastructure/production/README.md) | Private deployment scope and release gates |
| [API reference](docs/api-documentation.md) | Historical API documentation; running OpenAPI is authoritative |

## Attribution and responsible use

KrishiNect integrates data from separately attributed sources: PlantVillage (CC BY-SA evidence), historical DES/India Data Portal crop area/production/yield records via India Geodata (ODC-By catalogue metadata with unresolved rights caveats), measured soil moisture via [Zenodo](https://doi.org/10.5281/zenodo.22115379) (CC BY 4.0), official AGMARKNET/data.gov.in observations (via CSV and India API), Open-Meteo weather and OpenStreetMap mapping. Source-specific notes are maintained in the module model cards, [yield source review](ml-services/yield-prediction/ATTRIBUTION_AND_LICENSE.md), [moisture attribution](ml-services/irrigation-engine/ATTRIBUTION_AND_LICENSE.md) and [historical market source review](ml-services/price-forecasting/ATTRIBUTION_AND_LICENSE.md). Crop and fertilizer dataset rights also require separate review. No blanket open-source or redistribution licence for all code, data and model artifacts is implied by this README.

KrishiNect is intended for responsible agricultural decision support and research. Predictions are not independent agronomic diagnoses, fertilizer prescriptions, irrigation quantities, guaranteed crop outcomes or live price forecasts. Consult qualified agricultural experts and verify local measurements and source dates before acting.

---

<div align="center">
  <strong>KrishiNect</strong><br />
  Built by Meghna Tomar · BTech Computer Science · Non-commercial portfolio research<br />
  <em>Rooted in nature. Driven by intelligence.</em>
</div>
