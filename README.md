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
  · <a href="https://krishinect.meghnatomar.live"><strong>Live application</strong></a> · <a href="#engineering-at-a-glance">Engineering metrics</a>
  · <a href="#getting-started">Getting started</a>
  · <a href="#release-status">Release status</a>
</div>

## Overview

**[Explore KrishiNect live](https://krishinect.meghnatomar.live)**

KrishiNect is an agricultural intelligence and decision-support platform that unifies geospatial field management, applied machine learning, agricultural information, market intelligence and farmer–buyer commerce. Designed around real agricultural workflows, it brings the journey from field to market into one integrated digital workspace.

What began as a first-year hackathon idea evolved into a full-stack engineering project with six independent intelligence services, a geospatial database, secure role-based identity, auditable market-data synchronization and a distinctive, responsive product interface.

**Launched on 30 December 2026.** Deployed on Microsoft Azure with containerized services, HTTPS, Google Sign-In, an isolated PostgreSQL/PostGIS database and a scheduled operational data pipeline. Integrated local acceptance and consolidated live end-to-end acceptance were completed, as confirmed by the project owner.

| Intelligence | Geospatial engineering | Data infrastructure | Product experience |
| --- | --- | --- | --- |
| 6 dedicated services | PostGIS field polygons and spatial queries | 30,341 verified launch observations | Farmer, buyer and admin workspaces |
| ML classification, CNN and Grad-CAM | Revision-aware GIS records | Daily 8 PM IST synchronization | Living Terrain design system |
| Historical yield and market references | Field-linked intelligence | 35 curated knowledge resources | Secure authentication and commerce |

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

Six independently served intelligence capabilities combine four trained ML/DL models, a deterministic moisture estimator and historical market intelligence. Each is designed around its own data, validation protocol and serving contract.

| Module | Selected approach | Benchmark / serving evidence | Supported interpretation |
| --- | --- | --- | --- |
| [M01 · Crop recommendation](ml-services/crop-recommendation/research/final_evaluation.md) | Extra Trees classifier | 99.70% accuracy; macro-F1 99.70%; n=330 | 22-class structured crop benchmark; not validated individual field advice. |
| [M02 · Fertilizer recommendation](ml-services/fertilizer-recommendation/MODEL_CARD.md) | Extra Trees + preprocessing pipeline | 95.46% accuracy; macro-F1 97.12%; n=903 | 19 fertilizer categories, not fertilizer quantities or prescriptions. |
| [M03 · Plant disease detection](ml-services/disease-detection/reports/M03_MODEL_CARD.md) | Custom PyTorch CNN, 427,174 trainable parameters | 98.54% accuracy; macro-F1 98.11%; n=7,860 | 38 controlled PlantVillage crop/disease combinations; Grad-CAM shows model attention, not validated lesion localization. |
| [M04 · Regional yield estimation](ml-services/yield-prediction/reports/MODEL_CARD.md) | Random Forest regressor | R² 0.9494; MAE 0.6065; RMSE 1.9387 t/ha; n=16,762 | Historical district/crop/season reference, not individual-farm or current-season prediction. |
| [M05 · Soil moisture estimation](ml-services/irrigation-engine/reports/MODEL_CARD.md) | Untrained persistence baseline | R² 0.9521; MAE 0.3815; RMSE 0.7336 percentage points; n=537 | Next-day measured volumetric moisture at 50 cm, one monitored Karnataka site; not irrigation quantity or dosage. |
| [M06 · Historical market intelligence](ml-services/price-forecasting/reports/M06_V21_FINAL_QUALIFICATION.md) | Dated historical exploration; last-observed research baseline | 50 supported historical series | Observed-price exploration, not future forecasts. |

### Model engineering and scientific integrity

- **Reproducible research:** frozen data splits, validation-led model selection, explicit acceptance gates, versioned inference contracts and checksum-verified artifact packaging.
- **Explainable computer vision:** a custom 427,174-parameter CNN with Grad-CAM attention visualization and independent image-format validation.
- **Deployment parity:** 12/12 historical yield reference cases matched after container hardening, with maximum absolute numerical discrepancy of 1.42e-14.
- **Evidence-driven promotion:** historical market intelligence serves observed prices; experimental forecasting remains a separate research workstream. Soil moisture deliberately uses a deterministic persistence approach.

Model metrics describe the documented held-out benchmarks, not guaranteed real-world agricultural outcomes. Model cards and linked research reports detail evaluation protocols, scope and limitations. Private model binaries and raw datasets are not distributed with this source repository.

## Operational mandi data engineering

The operational price pipeline is independent of M06 forecasting research. It combines official CSV ingestion, provider adapters, bounded retrieval, geographic partitioning, snapshot reconciliation and idempotent transactional upserts.

| Accepted operational evidence | Result |
| --- | ---: |
| Official observations preserved from 28 December 2026 | 16,200 |
| New observations retrieved for 29 December 2026 | 14,141 |
| Official observations verified at production launch (28–29 Dec) | 30,341 |
| Accepted live India API requests | 171 |
| State/UT coverage of the 29 December snapshot | 27 |
| Distinct state/district reporting identities in that snapshot | 477 |
| Commodity taxonomy entries after publication | 283 |
| Duplicate observation identity groups | 0 |
| Idempotent replay of the new snapshot | 14,141 unchanged |
| Approved Knowledge Hub resources / indexed passages | 35 / 55 |

The complete India API snapshot passed live acceptance against a disposable PostgreSQL/PostGIS database. Retrieval reconciled overflow partitions against source counts and version metadata despite the provider's 1,000-record response cap. The accepted snapshot was later imported into the normal development database from retained verified evidence, without repeating network retrieval. Existing official observations and five unverified legacy rows were preserved; the latter are not counted as official prices.

Provider-specific cooldowns, rate limits, maximum request/row bounds, version consistency, validation, concurrency protection and audit evidence remain enforced. A single external scheduler runs daily at 20:00 IST, with administrator-triggered synchronization also supported. The first production India API synchronization completed successfully on 30 December 2026 at 20:05:35 IST; updated records were confirmed in the live application. Official API and manual CSV fallback remain available configuration paths, and nearby-location coverage is intentionally limited. All data counts are dated acceptance evidence, not a live counter.

See [India API qualification and live acceptance](docs/engineering/MANDI_SECONDARY_PROVIDER_QUALIFICATION.md), [daily synchronization implementation](docs/engineering/MANDI_DAILY_SYNC_IMPLEMENTATION.md) and [catalogue expansion](docs/engineering/KNOWLEDGE_CATALOGUE_EXPANSION.md).

## System architecture

```mermaid
flowchart LR
    U[Farmer / Buyer / Admin / Visitor] -->|HTTPS| EDGE[Nginx / Azure VM]
    EDGE --> WEB[React + TypeScript]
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
    JOB[systemd timer - 20:00 IST] -->|Atomic import| DB
    JOB -->|Bounded snapshot retrieval| MARKET
```

The deployed topology uses Nginx HTTPS ingress on Azure, with a same-origin web/API boundary and private database and service networks. Browser clients interact with the backend gateway instead of directly invoking inference services. PostgreSQL owns application state and spatial data; inference services independently validate input and artifact integrity. External providers are enabled only where configured and authorized.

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

The production release runs eight application containers (web, gateway and six intelligence services) alongside a dedicated PostgreSQL/PostGIS container. Nginx handles public HTTPS; inference and database services are not exposed on public host ports. The daily synchronization job runs outside the web-worker lifecycle.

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
├── infrastructure/          # Local Compose and production configuration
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

Container delivery includes digest verification, dependency remediation, runtime vulnerability screening and time-bounded residual-risk review. See the [security and release evidence](docs/engineering/RELEASE_IMAGE_SECURITY_CHECKPOINT.md) for exact scan findings, approvals and maintenance requirements.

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

Local acceptance covered farmer, buyer and administrator workflows, authentication, field GIS, intelligence modules, marketplace and operational data. On 30 December 2026, all six deployed services passed gateway connectivity verification, and the project owner confirmed successful consolidated live end-to-end testing. See the [acceptance plan](docs/engineering/FINAL_CONSOLIDATED_ACCEPTANCE_PLAN.md) and [public release record](docs/engineering/PUBLIC_RELEASE_CLOSURE.md).

## Security and data governance

- Role- and resource-level server authorization; frontend navigation is not a security boundary.
- bcrypt password verification, rotating HttpOnly refresh cookies, session revocation, replay protection and coordinated refresh during React initialization. Email verification and recovery enforce single-use action-token lifecycles and generic account responses.
- Explicit Google identity verification and account-linking safeguards; no public administrator onboarding through Google.
- Validated uploads, bounded requests, stable pagination, checked geometry, revision conflicts, participant ownership and transaction boundaries.
- Source/version metadata, auditable import results, provider cooldowns, strict deduplication and preservation of historical observations.
- No real credentials, private uploads, authentication tokens, database backups, raw research datasets, trained model artifacts or temporary runtime output should be committed. Model checksums establish artifact integrity, not scientific validity or usage rights.

Read the [public privacy policy](https://krishinect.meghnatomar.live/privacy). The project preserves source-specific attribution and maintains separate data, model and provider governance records.

## Release status

**Public release · 30 December 2026**

| Deployment milestone | Verified evidence |
| --- | --- |
| Public application | [krishinect.meghnatomar.live](https://krishinect.meghnatomar.live) — Azure, Docker, Nginx and HTTPS |
| Application delivery | Digest-verified Linux images; source revision `4143b4c` |
| Database | PostgreSQL 18.7 / PostGIS 3.7; Alembic revision `014_google_oidc` |
| Intelligence gateway | All six services connected; inference contracts and historical serving verified |
| Operational mandi | 30,341 verified launch observations; first scheduled production sync succeeded |
| Knowledge Hub | 35 approved resources / 55 indexed passages |
| Identity | SMTP and Google OAuth configured; role-aware account workflows |
| Acceptance | Owner-confirmed live end-to-end success |

The [public release record](docs/engineering/PUBLIC_RELEASE_CLOSURE.md) captures deployment provenance, validation results and operational maintenance. The platform is a non-commercial portfolio project with explicit scientific scope and source attribution.

## Documentation

| Document | Purpose |
| --- | --- |
| [Product Development Master](KrishiNect_Product_Development_Master_FINAL.md) | Complete product scope and feature roadmap |
| [Execution plan](docs/engineering/EXECUTION_PLAN.md) | Work packages and qualification gates |
| [Development handoff](docs/engineering/DEVELOPMENT_HANDOFF.md) | Detailed engineering context and checkpoint history |
| [Engineering task register](docs/engineering/FINAL_REMAINING_TASK_REGISTER.md) | Historical implementation and acceptance tracking |
| [Integrated local candidate](docs/engineering/LOCAL_INTEGRATED_RELEASE_CANDIDATE.md) | Guarded setup, database reconciliation and startup evidence |
| [Frontend and UX design master](docs/engineering/FRONTEND_DESIGN_AND_UX_MASTER.md) | Living Terrain product design and accessibility requirements |
| [Public release record](docs/engineering/PUBLIC_RELEASE_CLOSURE.md) | Azure deployment, acceptance and maintenance |
| [API reference](docs/api-documentation.md) | Historical API documentation; running OpenAPI is authoritative |

## Attribution and responsible use

KrishiNect integrates data from separately attributed sources: PlantVillage (CC BY-SA evidence), historical DES/India Data Portal crop area/production/yield records via India Geodata (ODC-By catalogue metadata; see source review), measured soil moisture via [Zenodo](https://doi.org/10.5281/zenodo.22115379) (CC BY 4.0), official AGMARKNET/data.gov.in observations (via CSV and India API), Open-Meteo weather and OpenStreetMap mapping. Source-specific notes are maintained in the module model cards, [yield source review](ml-services/yield-prediction/ATTRIBUTION_AND_LICENSE.md), [moisture attribution](ml-services/irrigation-engine/ATTRIBUTION_AND_LICENSE.md) and [historical market source review](ml-services/price-forecasting/ATTRIBUTION_AND_LICENSE.md). Dataset-specific scope and permissions are documented in the source reviews. No blanket open-source or redistribution licence for all code, data and model artifacts is implied by this README.

KrishiNect is intended for responsible agricultural decision support and research. Predictions are not independent agronomic diagnoses, fertilizer prescriptions, irrigation quantities, guaranteed crop outcomes or live price forecasts. Consult qualified agricultural experts and verify local measurements and source dates before acting.

---

<div align="center">
  <strong>KrishiNect</strong><br />
  Built by Meghna Tomar · BTech Computer Science · Non-commercial portfolio research<br />
  <em>Rooted in nature. Driven by intelligence.</em>
</div>
