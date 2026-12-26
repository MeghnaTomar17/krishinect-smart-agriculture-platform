# KrishiNect execution plan — R00 Git baseline follow-up
26 December 2026 IST. **BLOCKED: Git metadata is read-only in this execution environment.** Owner approved baseline stabilization only; R01 not begun. See R00_REPOSITORY_EXECUTION_AUDIT_2026-12-26.md for full F01–F27/R00–R10 and schedule. This plan is not a claim that reviewed features have newly passed tests.

## Git baseline recovery
Original branch main, HEAD 734c59fdaa4e22b923330090f3229c45293ec905. Initial 113 modified + 144 untracked = 257 paths (including R00 audit); no staged files. .gitignore now excludes .pytest-tmp-*/, runtime media under root/backend uploads (retains .gitkeep), frontend/*.tsbuildinfo and generated vite.config.js/.d.ts. Nine test scratch files and seven upload files become ignored, not deleted. The four already tracked generated files remain dirty until git rm --cached explicitly untracks them; TS sources and config remain tracked. vite.config.ts and tsconfig.node.json composite emit, package build tsc -b && vite build, and generated JS/d.ts confirm the generated origin. Attempted only git add -- .gitignore; fatal index.lock Permission denied. No stage/commit/push; no bypass. On a normal writable Git session, confirm current status and exact matching file contents before acting.

Review method: machine-enumerated all 113 changed tracked diffs, all hunk headers and added-line patterns, inspected untracked text/metadata (excluding temp binary and private uploads), reviewed targeted cross-domain code, migrations, artifacts, logs, candidate secret flags, and static Python/JSON parsing. No syntax/JSON parsing errors on inspected dirty candidates; tracked git diff --check passed. This is not exhaustive semantic line-by-line security review of every hunk; before staging, review actual relevant diff and dependencies. Flagged credential-shaped values are explicit test fixture literals or documentation placeholders, not observed real credentials. No external secret scanner was run. Do not include ignored .env/credentials, local raw data, local checkpoints or uploaded media.

### Ordered scoped commits (only with writable .git)
- Hygiene: stage .gitignore; untrack only the four generated paths listed below with explicit git rm --cached -- paths (keeps files). Recheck staged patch and git diff --cached --check. No deletion of runtime files.
- Backend group: includes intertwined foundation/config/auth/migrations and GIS/marketplace/communication routes in one cohesive snapshot, because main.py and shared model/router changes depend on each other. Split into foundation/auth/features if actual hunk review confirms each intermediate commit importable. Do not stage unrelated changes.
- Frontend group: app UI, tooling/package lock and test config. Tests commit immediately afterward (test setup imported by config; include setup with frontend if needed for working intermediate checkpoint).
- Disease group: existing notebooks, source, tests and compact reproducibility metadata. Preserve outputs; review PlantVillage redistribution/attribution and any private path metadata before public push. Training notebooks and existing checkpoint source are not a newly qualified model.
- Regression tests and docs: include existing docs, audit, this plan, handoff and implementation log. Markdown hard line breaks and trailing spaces in two Python notebook-builder scripts identified; review and resolve git diff --cached --check without changing model/notebook contents. Do not bypass check. Private operational paths in docs should be reviewed before any future public push. No push authorized.
- Before each commit: explicit paths only; git diff --cached --stat; git diff --cached --check (exit 0 required); review full staged hunks and ensure intended paths only. Then commit with scope and record SHA. Do not use blanket git add, destructive reset/clean/stash or history rewriting. After all checkpoints, git status --short must be clean or identify exact unreconciled paths. Future commits must update handoff/log with actual hashes, not placeholders.

### Exact candidate path inventory (at plan generation)
No paths below are staged now. Recheck live list before using; generated entries are untrack-only, not stage-current-content. New plan/handoff paths must be included in docs group after reviewing. Existing ignored root roadmap.md remains local.


#### 0: Generated tracked files — untrack only, keep working copies

- M `frontend/tsconfig.node.tsbuildinfo`
- M `frontend/tsconfig.tsbuildinfo`
- M `frontend/vite.config.d.ts`
- M `frontend/vite.config.js`

#### 0: Hygiene

- M `.gitignore`

#### 1: Backend foundation, auth, GIS, marketplace and communication

- M `backend/.env.example`
- M `backend/Dockerfile`
- M `backend/alembic.ini`
- M `backend/app/ai_modules/ai_assistant/client.py`
- M `backend/app/ai_modules/disease_detection/client.py`
- M `backend/app/ai_modules/irrigation_engine/client.py`
- M `backend/app/ai_modules/price_forecasting/client.py`
- M `backend/app/ai_modules/weather_intelligence/client.py`
- M `backend/app/ai_modules/yield_prediction/client.py`
- M `backend/app/core/config.py`
- M `backend/app/core/constants.py`
- M `backend/app/core/dependencies.py`
- M `backend/app/core/security.py`
- M `backend/app/database/seed.py`
- M `backend/app/database/session.py`
- M `backend/app/main.py`
- M `backend/app/middleware/auth_middleware.py`
- M `backend/app/middleware/logging_middleware.py`
- M `backend/app/models/__init__.py`
- M `backend/app/models/crop_listing.py`
- M `backend/app/models/mandi_price.py`
- M `backend/app/models/message.py`
- M `backend/app/models/notification.py`
- M `backend/app/models/user.py`
- M `backend/app/routers/auth.py`
- M `backend/app/routers/crops.py`
- M `backend/app/routers/mandi.py`
- M `backend/app/routers/maps.py`
- M `backend/app/routers/messages.py`
- M `backend/app/routers/notifications.py`
- M `backend/app/schemas/auth.py`
- M `backend/app/schemas/crop.py`
- M `backend/app/schemas/mandi.py`
- M `backend/app/schemas/map.py`
- M `backend/app/schemas/message.py`
- M `backend/app/schemas/user.py`
- M `backend/app/services/auth_service.py`
- M `backend/app/services/crop_service.py`
- M `backend/app/services/gis_service.py`
- M `backend/app/services/mandi_service.py`
- M `backend/app/services/message_service.py`
- M `backend/app/services/notification_service.py`
- M `backend/app/utils/geo_utils.py`
- M `backend/app/utils/helpers.py`
- M `backend/app/utils/pagination.py`
- M `backend/app/utils/uploads.py`
- M `backend/app/utils/validators.py`
- M `backend/requirements.txt`
- M `infrastructure/docker-compose.yml`
- ?? `backend/alembic/versions/003_domain_integrity_constraints.py`
- ?? `backend/alembic/versions/004_auth_lifecycle.py`
- ?? `backend/app/core/database_safety.py`
- ?? `backend/app/core/errors.py`
- ?? `backend/app/models/auth_session.py`
- ?? `backend/app/routers/analytics.py`
- ?? `backend/app/routers/weather.py`
- ?? `backend/app/schemas/analytics.py`
- ?? `backend/app/schemas/notification.py`
- ?? `backend/app/schemas/weather.py`
- ?? `backend/app/services/analytics_service.py`
- ?? `backend/app/services/auth_rate_limiter.py`
- ?? `backend/app/services/email_delivery.py`
- ?? `backend/app/services/weather_provider.py`
- ?? `backend/app/services/weather_service.py`

#### 2: Frontend feature and tooling baseline

- M `frontend/.env.example`
- M `frontend/package-lock.json`
- M `frontend/package.json`
- M `frontend/src/components/common/Button.tsx`
- M `frontend/src/components/common/Card.tsx`
- M `frontend/src/components/forms/FormField.tsx`
- M `frontend/src/components/maps/MapContainer.tsx`
- M `frontend/src/components/marketplace/ListingCard.tsx`
- M `frontend/src/context/AuthContext.tsx`
- M `frontend/src/hooks/useMap.ts`
- M `frontend/src/hooks/useUnreadMessages.ts`
- M `frontend/src/index.css`
- M `frontend/src/layouts/AuthLayout.tsx`
- M `frontend/src/layouts/DashboardLayout.tsx`
- M `frontend/src/pages/analytics/Analytics.tsx`
- M `frontend/src/pages/auth/Login.tsx`
- M `frontend/src/pages/auth/Register.tsx`
- M `frontend/src/pages/dashboard/BuyerDashboard.tsx`
- M `frontend/src/pages/dashboard/FarmerDashboard.tsx`
- M `frontend/src/pages/maps/FarmMap.tsx`
- M `frontend/src/pages/marketplace/CreateListing.tsx`
- M `frontend/src/pages/marketplace/CropDetails.tsx`
- M `frontend/src/pages/marketplace/CropListings.tsx`
- M `frontend/src/pages/marketplace/MyListings.tsx`
- M `frontend/src/pages/messages/Chat.tsx`
- M `frontend/src/pages/profile/Profile.tsx`
- M `frontend/src/routes/AppRoutes.tsx`
- M `frontend/src/services/api.ts`
- M `frontend/src/services/authService.ts`
- M `frontend/src/services/cropService.ts`
- M `frontend/src/services/mapService.ts`
- M `frontend/src/services/messageService.ts`
- M `frontend/src/types/mandi.ts`
- M `frontend/src/types/map.ts`
- M `frontend/src/types/marketplace.ts`
- M `frontend/src/types/message.ts`
- M `frontend/src/types/user.ts`
- M `frontend/vite.config.ts`
- ?? `frontend/eslint.config.js`
- ?? `frontend/src/pages/auth/CheckEmail.tsx`
- ?? `frontend/src/pages/auth/ForgotPassword.tsx`
- ?? `frontend/src/pages/auth/ResetPassword.tsx`
- ?? `frontend/src/pages/auth/VerifyEmail.tsx`
- ?? `frontend/src/pages/marketplace/listingValidation.ts`
- ?? `frontend/src/pages/notifications/Notifications.tsx`
- ?? `frontend/src/pages/profile/AccountSecurity.tsx`
- ?? `frontend/src/pages/weather/Weather.tsx`
- ?? `frontend/src/services/analyticsService.ts`
- ?? `frontend/src/services/notificationService.ts`
- ?? `frontend/src/services/weatherService.ts`
- ?? `frontend/src/types/analytics.ts`
- ?? `frontend/src/types/notification.ts`
- ?? `frontend/src/types/weather.ts`

#### 3: Disease ML preparation and CNN baseline

- M `ml-services/disease-detection/README.md`
- M `ml-services/disease-detection/architecture.md`
- ?? `ml-services/disease-detection/.gitignore`
- ?? `ml-services/disease-detection/artifacts/.gitkeep`
- ?? `ml-services/disease-detection/data/metadata/.gitkeep`
- ?? `ml-services/disease-detection/data/metadata/dataset_registry.json`
- ?? `ml-services/disease-detection/data/metadata/plantvillage_attribution.md`
- ?? `ml-services/disease-detection/data/metadata/plantvillage_class_mapping.json`
- ?? `ml-services/disease-detection/data/metadata/plantvillage_preprocessing_config.json`
- ?? `ml-services/disease-detection/data/processed/.gitkeep`
- ?? `ml-services/disease-detection/data/raw/.gitkeep`
- ?? `ml-services/disease-detection/experiments/.gitkeep`
- ?? `ml-services/disease-detection/experiments/README.md`
- ?? `ml-services/disease-detection/notebooks/.gitkeep`
- ?? `ml-services/disease-detection/notebooks/01_plantvillage_data_exploration.ipynb`
- ?? `ml-services/disease-detection/notebooks/02_dataset_preprocessing.ipynb`
- ?? `ml-services/disease-detection/notebooks/03_custom_cnn_baseline.ipynb`
- ?? `ml-services/disease-detection/reports/.gitkeep`
- ?? `ml-services/disease-detection/reports/dataset_provenance.md`
- ?? `ml-services/disease-detection/reports/plantvillage_audit_summary.json`
- ?? `ml-services/disease-detection/reports/plantvillage_class_distribution.csv`
- ?? `ml-services/disease-detection/reports/plantvillage_crop_distribution.csv`
- ?? `ml-services/disease-detection/reports/plantvillage_dataset_audit.md`
- ?? `ml-services/disease-detection/reports/plantvillage_duplicate_group_manifest.csv`
- ?? `ml-services/disease-detection/reports/plantvillage_extensions.csv`
- ?? `ml-services/disease-detection/reports/plantvillage_filename_leaf_group_manifest.csv`
- ?? `ml-services/disease-detection/reports/plantvillage_identical_phash_group_manifest.csv`
- ?? `ml-services/disease-detection/reports/plantvillage_image_modes.csv`
- ?? `ml-services/disease-detection/reports/plantvillage_image_quality.csv`
- ?? `ml-services/disease-detection/reports/plantvillage_integrity_verification.json`
- ?? `ml-services/disease-detection/reports/plantvillage_notebook_execution_artifact.json`
- ?? `ml-services/disease-detection/reports/plantvillage_perceptual_review_manifest.csv`
- ?? `ml-services/disease-detection/reports/plantvillage_preprocessing_report.md`
- ?? `ml-services/disease-detection/reports/plantvillage_preprocessing_summary.json`
- ?? `ml-services/disease-detection/reports/plantvillage_split_manifest_checksums.json`
- ?? `ml-services/disease-detection/reports/plantvillage_stage4_integrity_verification.json`
- ?? `ml-services/disease-detection/reports/plantvillage_training_class_availability.csv`
- ?? `ml-services/disease-detection/reports/plantvillage_training_readiness.json`
- ?? `ml-services/disease-detection/reports/plantvillage_training_readiness.md`
- ?? `ml-services/disease-detection/reports/plantvillage_unexpected_entries.csv`
- ?? `ml-services/disease-detection/reports/plantvillage_within_class_similarity_manifest.csv`
- ?? `ml-services/disease-detection/reports/stage3c_run_handoff.md`
- ?? `ml-services/disease-detection/requirements.in`
- ?? `ml-services/disease-detection/requirements.txt`
- ?? `ml-services/disease-detection/scripts/build_plantvillage_notebook.py`
- ?? `ml-services/disease-detection/scripts/build_plantvillage_training_readiness.py`
- ?? `ml-services/disease-detection/scripts/prepare_plantvillage_splits.py`
- ?? `ml-services/disease-detection/src/.gitkeep`
- ?? `ml-services/disease-detection/src/cnn_v1.py`
- ?? `ml-services/disease-detection/src/plantvillage_audit.py`
- ?? `ml-services/disease-detection/src/plantvillage_pipeline.py`
- ?? `ml-services/disease-detection/src/training_readiness.py`
- ?? `ml-services/disease-detection/tests/.gitkeep`
- ?? `ml-services/disease-detection/tests/test_cnn_v1.py`
- ?? `ml-services/disease-detection/tests/test_plantvillage_audit.py`
- ?? `ml-services/disease-detection/tests/test_plantvillage_pipeline.py`
- ?? `ml-services/disease-detection/tests/test_training_readiness.py`

#### 4: Regression and security tests

- M `backend/tests/README.md`
- M `backend/tests/conftest.py`
- M `backend/tests/test_auth.py`
- M `backend/tests/test_crops.py`
- M `backend/tests/test_health.py`
- M `backend/tests/test_mandi.py`
- M `backend/tests/test_messages.py`
- ?? `backend/security_tests/async_helpers.py`
- ?? `backend/security_tests/test_auth_security.py`
- ?? `backend/security_tests/test_database_safety.py`
- ?? `backend/security_tests/test_gis_validation.py`
- ?? `backend/security_tests/test_marketplace_queries.py`
- ?? `backend/security_tests/test_message_notification_atomicity.py`
- ?? `backend/security_tests/test_message_pagination.py`
- ?? `backend/security_tests/test_notifications.py`
- ?? `backend/security_tests/test_safe_errors.py`
- ?? `backend/security_tests/test_schema_contracts.py`
- ?? `backend/security_tests/test_upload_references.py`
- ?? `backend/security_tests/test_upload_validation.py`
- ?? `backend/security_tests/test_weather_contracts.py`
- ?? `backend/tests/test_auth_lifecycle.py`
- ?? `backend/tests/test_notifications.py`
- ?? `frontend/src/components/marketplace/ListingCard.test.tsx`
- ?? `frontend/src/pages/auth/authPages.test.tsx`
- ?? `frontend/src/pages/dashboard/Dashboards.test.tsx`
- ?? `frontend/src/pages/maps/FarmMap.test.tsx`
- ?? `frontend/src/pages/marketplace/CropListings.test.tsx`
- ?? `frontend/src/pages/marketplace/listingValidation.test.ts`
- ?? `frontend/src/pages/messages/Chat.test.tsx`
- ?? `frontend/src/pages/notifications/Notifications.test.tsx`
- ?? `frontend/src/pages/weather/Weather.test.tsx`
- ?? `frontend/src/routes/ProtectedRoutes.test.tsx`
- ?? `frontend/src/services/api.auth.test.ts`
- ?? `frontend/src/services/cropService.test.ts`
- ?? `frontend/src/test/setup.ts`

#### 5: Documentation and audit

- M `README.md`
- M `backend/README.md`
- M `backend/alembic/versions/README.md`
- M `docs/api-documentation.md`
- M `docs/architecture.md`
- M `docs/database-schema.md`
- M `docs/deployment-guide.md`
- M `docs/future-ai-modules.md`
- M `docs/gis-module.md`
- M `docs/roadmap.md`
- M `frontend/README.md`
- M `infrastructure/README.md`
- M `ml-services/README.md`
- ?? `KrishiNect_Product_Development_Master_FINAL.md`
- ?? `MANUAL_ACTIONS.md`
- ?? `architecture.md`
- ?? `docs/engineering/ADMIN_REQUIREMENTS.md`
- ?? `docs/engineering/ARCHITECTURE_DECISIONS.md`
- ?? `docs/engineering/AUTHENTICATION_ARCHITECTURE.md`
- ?? `docs/engineering/DISPOSABLE_POSTGIS_TEST_SETUP.md`
- ?? `docs/engineering/FARM_HISTORY_SCHEMA_REVIEW.md`
- ?? `docs/engineering/GIS_GAP_ANALYSIS.md`
- ?? `docs/engineering/IMPLEMENTATION_LOG.md`
- ?? `docs/engineering/MARKETPLACE_GAP_ANALYSIS.md`
- ?? `docs/engineering/PRODUCTION_READINESS.md`
- ?? `docs/engineering/R00_REPOSITORY_EXECUTION_AUDIT_2026-12-26.md`
- ?? `docs/engineering/REPOSITORY_AUDIT.md`
- ?? `docs/engineering/TESTING_STRATEGY.md`

#### Additional new docs for this follow-up
- `docs/engineering/EXECUTION_PLAN.md`
- `docs/engineering/DEVELOPMENT_HANDOFF.md`

## R01 exact next action
After baseline commits and owner review, restore dedicated isolated process-local DB credential and safety flags as in R00 §9 and DISPOSABLE_POSTGIS_TEST_SETUP.md. Confirm database name/role/host/extension; no dev DB. Run warning-strict current integration tests then repeat, security suite, frontend test/lint/build and browser two-account smoke. Fix verified defects and M01/M02 missing server-side farmer-role checks with regression tests. Do not retrain M01/M02; R04 parallel only separately approved. Source/label blockers for M04–M06 and M03 resume remain as detailed in handoff. Dates and workload estimates remain provisional.
