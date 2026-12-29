# KrishiNect — Smart Agriculture Platform

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="frontend/public/brand/logo-dark.svg" />
  <img src="frontend/public/brand/logo-light.svg" alt="KrishiNect" width="320" />
</picture>

KrishiNect is a portfolio engineering and agricultural intelligence project combining a farmer/buyer marketplace, privately owned farm and field GIS, field activity history, messaging, notifications, administration, cited knowledge retrieval and six agricultural intelligence modules. The platform is under staged development and release qualification, **not a publicly deployed or production-ready service**.

## Platform and architecture

- React / TypeScript / Vite frontend with farmer, buyer, administrator and public marketplace routes; Leaflet mapping and field history.
- FastAPI backend, SQLAlchemy, PostgreSQL/PostGIS, Alembic, authenticated role and resource ownership, refresh rotation and session revocation, private prediction history.
- Isolated Python inference services with qualified artifact checks, versioned response contracts, readiness and controlled errors. Development stack is intentionally not a production deployment recipe.

| Module | Current scope and status |
|---|---|
| M01 Crop recommendation | Trained and integrated; historical live farmer acceptance. |
| M02 Fertilizer recommendation | Trained and integrated; historical live farmer acceptance. |
| M03 Plant disease detection | CNN-V1 controlled PlantVillage holdout accuracy 98.5369%, macro-F1 98.1144%; qualified standalone; platform adapter/UI implemented, current acceptance pending. Not a validated field diagnosis. |
| M04 Yield estimation | Random Forest, heldout 16,762 historical observations, R2 0.949391, MAE 0.606526 t/ha; historical regional estimate only, qualified standalone, platform acceptance pending. Source rights remain review-gated for redistribution/commercial use. |
| M05 Next-day measured soil moisture | Deterministic **untrained** persistence baseline; 537 heldout observations, MAE 0.381485 percentage points, RMSE 0.733627; single monitored site/50 cm scope only. No irrigation prescription or validated cross-site prediction. Qualified standalone, platform acceptance pending; trained-model qualification gap. |
| M06 Mandi price forecasting | Immutable v1 selection and v2 expanded workflow; final source/holdout qualification and integration pending. No claim of a completed price forecast product. |

No model output is a substitute for professional agronomic advice. Live weather, verified official mandi ingestion, approved knowledge corpus, complete premium UX/accessibility, and production security/operations gates remain pending. Experimental data, model binaries, credentials and runtime files are intentionally excluded from Git.

## Development and verification

Start with the complete [Product Development Master](KrishiNect_Product_Development_Master_FINAL.md), [execution plan](docs/engineering/EXECUTION_PLAN.md) and [development handoff](docs/engineering/DEVELOPMENT_HANDOFF.md). The latest [overnight checkpoint](docs/engineering/OVERNIGHT_EXECUTION_REPORT.md) documents current working-tree changes, reproducible commands, all F01–F27/R00–R10 acceptance gaps and limitations. The earlier Stage 3A dataset exploration and environment setup is documented within [M03](ml-services/disease-detection/README.md) and its historical engineering records.

Owner-committed baseline `776e68f` passed 113 backend security, 95 database integration (two runs), and 60 frontend tests, TypeScript/lint/build plus broad browser smoke. Current uncommitted candidate security suite: 161 passed and two managed-Windows skips, 99 warning-strict disposable database cases passed twice (161.24s / 171.43s, zero failures/errors/skips), 72 frontend tests passed across 20 files (14.79s), TypeScript passed, ESLint zero warnings, production build passed (2.40s). Main bundle reduced to 285.14 KB (89.67 KB gzip), with no oversized-chunk warning. Automated frontend and database acceptance complete; detailed browser acceptance remains pending; see the [consolidated M01–M05 browser workflow](docs/engineering/M01_M05_BROWSER_ACCEPTANCE.md). Do not add repeated runs to distinct counts or confuse historical evidence with current candidate acceptance.

Use only the documented guarded disposable database script and loopback service startup for integration tests. Never point tests at development or production databases. See [deployment guide](docs/deployment-guide.md) for boundaries and [API documentation](docs/api-documentation.md) for current interfaces. No public service URL or completed deployment is claimed.
