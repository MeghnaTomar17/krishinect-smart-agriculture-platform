# Proposed release commit groups — 29 December 2026 IST

Baseline `main` at `776e68f`. Inventory at initial review: 112 tracked modifications, 243 untracked files before creating this plan; 356 distinct planned paths including this document. The subsequent marketplace fixture correction adds one tracked path (`backend/tests/test_crops.py`), for 357 planned paths. Index was empty. No Git writes performed. Exact allowlist is provisional; review staged diffs before any owner-approved commit. This is inventory classification, not a claim that every source line or public distribution right was independently approved.

## Mandatory review before staging

- Keep secrets, local `.env`, backups, database dumps, operational CSV transfer, virtual environments, raw/processed data, runtime images/uploads, experiments, private previews and model checkpoints out of all groups. Existing M01 tracked model needs separate release-rights decision; do not alter history or add more binaries.
- New source notebooks have zero output cells; generated/derived ML reports and feature-importance plot/CSV still need existing source-rights review before public distribution. Exclude restricted outputs if unresolved. Do not stage Group 1–3 blindly.
- Reviewed name and size inventory: no untracked candidate exceeded 1 MB. Known-format secret scan found no private keys, Google client secrets, GitHub/AWS/OpenAI-style tokens; database URI hits are configured example/default/test/sentinel or variable references, not a proof of absence of arbitrary secrets. Review notebook metadata and example settings on staged diff. No private Grad-CAM preview in production dist.
- Keep code freeze: no additional live retrieval, M06 forecasting unavailable, official cooldown preserved. Owner-approved fresh development backup exists; disposable export and consolidated integration pending credential.
- Final staged checks per group: `git diff --cached --name-only`, `git diff --cached --check`, `git diff --cached --stat`, and `git diff --cached`. Do not stage an unreviewed path. No push until owner grants approval.

## Group 1: ML M04 source and documentation (28 paths)

Proposed commit: `feat(ml): preserve M04 historical yield estimation source and qualification`

```powershell
$paths = @(
    'ml-services/yield-prediction/.gitattributes'
    'ml-services/yield-prediction/.gitignore'
    'ml-services/yield-prediction/ATTRIBUTION_AND_LICENSE.md'
    'ml-services/yield-prediction/DATASET_AUDIT.md'
    'ml-services/yield-prediction/PACKAGE_MANIFEST.json'
    'ml-services/yield-prediction/README.md'
    'ml-services/yield-prediction/notebooks/M04_Yield_EndToEnd.ipynb'
    'ml-services/yield-prediction/reports/COLAB_UPLOAD_README.md'
    'ml-services/yield-prediction/reports/MODEL_CARD.md'
    'ml-services/yield-prediction/reports/export/feature_schema.json'
    'ml-services/yield-prediction/reports/export/manifest.json'
    'ml-services/yield-prediction/reports/export/model_metadata.json'
    'ml-services/yield-prediction/reports/final_completed.json'
    'ml-services/yield-prediction/reports/plots/feature_importance.csv'
    'ml-services/yield-prediction/reports/plots/feature_importance.png'
    'ml-services/yield-prediction/reports/run_identity.json'
    'ml-services/yield-prediction/reports/selection.json'
    'ml-services/yield-prediction/reports/test_metrics.json'
    'ml-services/yield-prediction/reports/validation_comparison.json'
    'ml-services/yield-prediction/requirements-colab.txt'
    'ml-services/yield-prediction/requirements-service.txt'
    'ml-services/yield-prediction/src/m04_data.py'
    'ml-services/yield-prediction/src/m04_train.py'
    'ml-services/yield-prediction/src/service.py'
    'ml-services/yield-prediction/tests/test_m04_helpers.py'
    'ml-services/yield-prediction/tests/test_m04_service.py'
    'ml-services/yield-prediction/verify_completed_run.py'
    'ml-services/yield-prediction/verify_upload.py'
)
# Only after explicit approval and review of the listed paths:
git add -- $paths
git diff --cached --name-only
git diff --cached --check
git diff --cached --stat
git diff --cached
# After reviewing and confirming this group contains only approved files:
# git commit -m "feat(ml): preserve M04 historical yield estimation source and qualification"
```

## Group 2: ML M05 source and documentation (28 paths)

Proposed commit: `feat(ml): preserve M05 persistence qualification and service`

```powershell
$paths = @(
    'ml-services/irrigation-engine/.gitignore'
    'ml-services/irrigation-engine/ATTRIBUTION_AND_LICENSE.md'
    'ml-services/irrigation-engine/Dockerfile.production'
    'ml-services/irrigation-engine/Dockerfile.production.dockerignore'
    'ml-services/irrigation-engine/INFERENCE_CONTRACT.md'
    'ml-services/irrigation-engine/README.md'
    'ml-services/irrigation-engine/architecture.md'
    'ml-services/irrigation-engine/notebooks/M05_Irrigation_EndToEnd.ipynb'
    'ml-services/irrigation-engine/reports/FINAL_PERSISTENCE_PROTOCOL.md'
    'ml-services/irrigation-engine/reports/MODEL_CARD.md'
    'ml-services/irrigation-engine/reports/RESIDUAL_V2_PROTOCOL.md'
    'ml-services/irrigation-engine/reports/source_audit.json'
    'ml-services/irrigation-engine/reports/standalone_qualification.json'
    'ml-services/irrigation-engine/requirements-colab.txt'
    'ml-services/irrigation-engine/requirements-service.txt'
    'ml-services/irrigation-engine/source_manifest.json'
    'ml-services/irrigation-engine/src/final_persistence.py'
    'ml-services/irrigation-engine/src/moisture_data.py'
    'ml-services/irrigation-engine/src/preflight.py'
    'ml-services/irrigation-engine/src/prepare_residual_v2.py'
    'ml-services/irrigation-engine/src/residual_v2.py'
    'ml-services/irrigation-engine/src/service.py'
    'ml-services/irrigation-engine/src/verify_completed_m05.py'
    'ml-services/irrigation-engine/tests/test_final_persistence.py'
    'ml-services/irrigation-engine/tests/test_m05_service.py'
    'ml-services/irrigation-engine/tests/test_moisture_data.py'
    'ml-services/irrigation-engine/tests/test_residual_v2.py'
    'ml-services/irrigation-engine/verify_package.py'
)
# Only after explicit approval and review of the listed paths:
git add -- $paths
git diff --cached --name-only
git diff --cached --check
git diff --cached --stat
git diff --cached
# After reviewing and confirming this group contains only approved files:
# git commit -m "feat(ml): preserve M05 persistence qualification and service"
```

## Group 3: ML M06 historical service and research evidence (52 paths)

Proposed commit: `feat(ml): preserve M06 historical-only service and research evidence`

```powershell
$paths = @(
    'ml-services/price-forecasting/.gitignore'
    'ml-services/price-forecasting/ATTRIBUTION_AND_LICENSE.md'
    'ml-services/price-forecasting/DATASET_AUDIT.md'
    'ml-services/price-forecasting/INFERENCE_CONTRACT.md'
    'ml-services/price-forecasting/MODEL_CARD.md'
    'ml-services/price-forecasting/README.md'
    'ml-services/price-forecasting/README_V2.md'
    'ml-services/price-forecasting/notebooks/M06_Mandi_Price_Forecast_EndToEnd.ipynb'
    'ml-services/price-forecasting/notebooks/M06_Mandi_Price_Forecast_EndToEnd_V2.ipynb'
    'ml-services/price-forecasting/reports/2025_SOURCE_RECONCILIATION_CHECKPOINT.md'
    'ml-services/price-forecasting/reports/M06_COMPLETION_CHECKPOINT.md'
    'ml-services/price-forecasting/reports/M06_V21_FINAL_QUALIFICATION.md'
    'ml-services/price-forecasting/reports/SOURCE_QUALIFICATION_REVIEW.md'
    'ml-services/price-forecasting/reports/V1_ARCHIVE_VERIFICATION.json'
    'ml-services/price-forecasting/reports/V2_CHECKPOINT.md'
    'ml-services/price-forecasting/reports/V2_PROTOCOL.md'
    'ml-services/price-forecasting/reports/annual_source_audit.json'
    'ml-services/price-forecasting/reports/provisional_preflight.json'
    'ml-services/price-forecasting/reports/source_parity.json'
    'ml-services/price-forecasting/reports/source_reconciliation_2025.json'
    'ml-services/price-forecasting/reports/source_reconciliation_2025_details.json'
    'ml-services/price-forecasting/reports/source_reverification.json'
    'ml-services/price-forecasting/requirements-colab.txt'
    'ml-services/price-forecasting/requirements-service.txt'
    'ml-services/price-forecasting/requirements-v2-colab.txt'
    'ml-services/price-forecasting/source_manifest.json'
    'ml-services/price-forecasting/src/api.py'
    'ml-services/price-forecasting/src/audit_source.py'
    'ml-services/price-forecasting/src/build_history.py'
    'ml-services/price-forecasting/src/build_v2_package.py'
    'ml-services/price-forecasting/src/diagnostic_preflight.py'
    'ml-services/price-forecasting/src/evaluate_final_v2.py'
    'ml-services/price-forecasting/src/expanded_data.py'
    'ml-services/price-forecasting/src/forecast_data.py'
    'ml-services/price-forecasting/src/inspect_2025_residuals.py'
    'ml-services/price-forecasting/src/qualified_preflight.py'
    'ml-services/price-forecasting/src/qualify_holdout_v2.py'
    'ml-services/price-forecasting/src/reconcile_2025_source.py'
    'ml-services/price-forecasting/src/report_validation_v2.py'
    'ml-services/price-forecasting/src/reverify_source.py'
    'ml-services/price-forecasting/src/serving_contract.py'
    'ml-services/price-forecasting/src/source_parity.py'
    'ml-services/price-forecasting/src/train_v2.py'
    'ml-services/price-forecasting/src/verify_v1.py'
    'ml-services/price-forecasting/tests/test_constant_rolling_std.py'
    'ml-services/price-forecasting/tests/test_expanded_v2.py'
    'ml-services/price-forecasting/tests/test_final_v2.py'
    'ml-services/price-forecasting/tests/test_forecast_data.py'
    'ml-services/price-forecasting/tests/test_inspect_2025_residuals.py'
    'ml-services/price-forecasting/tests/test_reconcile_2025_source.py'
    'ml-services/price-forecasting/tests/test_serving.py'
    'ml-services/price-forecasting/verify_package.py'
)
# Only after explicit approval and review of the listed paths:
git add -- $paths
git diff --cached --name-only
git diff --cached --check
git diff --cached --stat
git diff --cached
# After reviewing and confirming this group contains only approved files:
# git commit -m "feat(ml): preserve M06 historical-only service and research evidence"
```

## Group 4: Backend integration, auth, operational mandi and catalogue (74 paths)

Proposed commit: `feat(platform): close integrated auth intelligence mandi and knowledge foundations`

```powershell
$paths = @(
    'backend/.env.example'
    'backend/alembic/versions/012_mandi_commodity_scope.py'
    'backend/alembic/versions/013_knowledge_catalogue.py'
    'backend/alembic/versions/014_google_oidc.py'
    'backend/app/ai_modules/disease_detection/class_contract.py'
    'backend/app/ai_modules/disease_detection/client.py'
    'backend/app/ai_modules/regional_intelligence.py'
    'backend/app/assets/brand-symbol.png'
    'backend/app/core/config.py'
    'backend/app/core/errors.py'
    'backend/app/main.py'
    'backend/app/models/__init__.py'
    'backend/app/models/crop_category.py'
    'backend/app/models/google_auth.py'
    'backend/app/models/governance.py'
    'backend/app/models/mandi_market.py'
    'backend/app/models/user.py'
    'backend/app/routers/admin.py'
    'backend/app/routers/auth.py'
    'backend/app/routers/disease_detection.py'
    'backend/app/routers/google_auth.py'
    'backend/app/routers/maps.py'
    'backend/app/routers/price_forecasting.py'
    'backend/app/routers/regional_intelligence.py'
    'backend/app/schemas/admin.py'
    'backend/app/schemas/disease_detection.py'
    'backend/app/schemas/mandi.py'
    'backend/app/schemas/price_forecasting.py'
    'backend/app/schemas/regional_intelligence.py'
    'backend/app/schemas/weather.py'
    'backend/app/services/admin_cli.py'
    'backend/app/services/agmarknet_sync.py'
    'backend/app/services/analytics_service.py'
    'backend/app/services/auth_service.py'
    'backend/app/services/crop_service.py'
    'backend/app/services/email_delivery.py'
    'backend/app/services/field_history_service.py'
    'backend/app/services/google_oidc.py'
    'backend/app/services/india_mandi_sync.py'
    'backend/app/services/inquiry_service.py'
    'backend/app/services/knowledge_bundle.py'
    'backend/app/services/knowledge_service.py'
    'backend/app/services/mandi_daily_sync.py'
    'backend/app/services/mandi_import.py'
    'backend/app/services/mandi_service.py'
    'backend/app/services/observation_map.py'
    'backend/app/services/ogd_transport.py'
    'backend/app/services/prediction_history.py'
    'backend/app/services/weather_provider.py'
    'backend/app/services/weather_service.py'
    'backend/knowledge/additional_corpus.json'
    'backend/knowledge/starter_corpus.json'
    'backend/requirements.txt'
    'backend/security_tests/test_agmarknet_preparation.py'
    'backend/security_tests/test_auth_security.py'
    'backend/security_tests/test_disease_detection.py'
    'backend/security_tests/test_google_oidc.py'
    'backend/security_tests/test_india_mandi_sync.py'
    'backend/security_tests/test_knowledge_catalogue.py'
    'backend/security_tests/test_mandi_daily_sync.py'
    'backend/security_tests/test_non_ml_completion.py'
    'backend/security_tests/test_ogd_transport.py'
    'backend/security_tests/test_platform_stabilization.py'
    'backend/security_tests/test_price_forecasting.py'
    'backend/security_tests/test_regional_intelligence.py'
    'backend/security_tests/test_weather_contracts.py'
    'backend/tests/conftest.py'
    'backend/tests/test_crops.py'
    'backend/tests/test_disease_detection.py'
    'backend/tests/test_google_auth_lifecycle.py'
    'backend/tests/test_governance.py'
    'backend/tests/test_mandi.py'
    'backend/tests/test_mandi_import.py'
    'backend/tests/test_regional_intelligence.py'
)
# Only after explicit approval and review of the listed paths:
git add -- $paths
git diff --cached --name-only
git diff --cached --check
git diff --cached --stat
git diff --cached
# After reviewing and confirming this group contains only approved files:
# git commit -m "feat(platform): close integrated auth intelligence mandi and knowledge foundations"
```

## Group 5: Living Terrain frontend and brand (110 paths)

Proposed commit: `feat(frontend): finish Living Terrain brand and public experience`

```powershell
$paths = @(
    'frontend/index.html'
    'frontend/public/README.md'
    'frontend/public/brand/apple-touch-icon.png'
    'frontend/public/brand/favicon-16.png'
    'frontend/public/brand/favicon-32.png'
    'frontend/public/brand/favicon.svg'
    'frontend/public/brand/icon-192.png'
    'frontend/public/brand/icon-512.png'
    'frontend/public/brand/logo-dark.svg'
    'frontend/public/brand/logo-light.svg'
    'frontend/public/brand/logo-mono.svg'
    'frontend/public/brand/social.png'
    'frontend/public/brand/social.svg'
    'frontend/public/brand/symbol-dark.svg'
    'frontend/public/brand/symbol-mono.svg'
    'frontend/public/brand/symbol.svg'
    'frontend/public/google-signin-light.png'
    'frontend/public/living-terrain-hero.jpg'
    'frontend/public/manifest.webmanifest'
    'frontend/src/components/charts/PriceChart.test.tsx'
    'frontend/src/components/charts/PriceChart.tsx'
    'frontend/src/components/common/BrandLogo.test.tsx'
    'frontend/src/components/common/BrandLogo.tsx'
    'frontend/src/components/common/ConfirmDialog.tsx'
    'frontend/src/components/common/States.tsx'
    'frontend/src/components/fields/FieldOverviewMap.test.tsx'
    'frontend/src/components/fields/FieldOverviewMap.tsx'
    'frontend/src/components/fields/IntelligenceHistory.tsx'
    'frontend/src/components/fields/PredictionList.tsx'
    'frontend/src/components/mandi/MandiPresentation.tsx'
    'frontend/src/components/mandi/NearbyMarkets.test.tsx'
    'frontend/src/components/mandi/NearbyMarkets.tsx'
    'frontend/src/components/maps/MapContainer.test.tsx'
    'frontend/src/components/maps/MapContainer.tsx'
    'frontend/src/layouts/AuthLayout.tsx'
    'frontend/src/layouts/DashboardLayout.test.tsx'
    'frontend/src/layouts/DashboardLayout.tsx'
    'frontend/src/living-terrain.css'
    'frontend/src/main.tsx'
    'frontend/src/pages/Landing.css'
    'frontend/src/pages/Landing.test.tsx'
    'frontend/src/pages/Landing.tsx'
    'frontend/src/pages/PrivacyPolicy.css'
    'frontend/src/pages/PrivacyPolicy.tsx'
    'frontend/src/pages/admin/Admin.tsx'
    'frontend/src/pages/admin/DataManagement.test.tsx'
    'frontend/src/pages/admin/KnowledgeManagement.tsx'
    'frontend/src/pages/admin/MarketDataManagement.tsx'
    'frontend/src/pages/analytics/Analytics.tsx'
    'frontend/src/pages/auth/AuthGoogle.css'
    'frontend/src/pages/auth/CheckEmail.tsx'
    'frontend/src/pages/auth/GoogleAuth.test.tsx'
    'frontend/src/pages/auth/GoogleAuth.tsx'
    'frontend/src/pages/auth/GoogleContinue.tsx'
    'frontend/src/pages/auth/Login.tsx'
    'frontend/src/pages/auth/Register.tsx'
    'frontend/src/pages/auth/authPages.test.tsx'
    'frontend/src/pages/auth/googleNavigation.ts'
    'frontend/src/pages/auth/useGoogleStatus.ts'
    'frontend/src/pages/dashboard/BuyerDashboard.tsx'
    'frontend/src/pages/dashboard/Dashboards.test.tsx'
    'frontend/src/pages/dashboard/FarmerDashboard.tsx'
    'frontend/src/pages/farms/Farms.tsx'
    'frontend/src/pages/farms/FieldDetail.test.tsx'
    'frontend/src/pages/farms/FieldDetail.tsx'
    'frontend/src/pages/inquiries/Inquiries.test.tsx'
    'frontend/src/pages/inquiries/Inquiries.tsx'
    'frontend/src/pages/knowledge/Knowledge.css'
    'frontend/src/pages/knowledge/Knowledge.test.tsx'
    'frontend/src/pages/knowledge/Knowledge.tsx'
    'frontend/src/pages/mandi/MandiPrices.test.tsx'
    'frontend/src/pages/mandi/MandiPrices.tsx'
    'frontend/src/pages/maps/FarmMap.test.tsx'
    'frontend/src/pages/maps/FarmMap.tsx'
    'frontend/src/pages/marketplace/CreateListing.tsx'
    'frontend/src/pages/marketplace/CropListings.tsx'
    'frontend/src/pages/marketplace/MyListings.tsx'
    'frontend/src/pages/messages/Chat.test.tsx'
    'frontend/src/pages/messages/Chat.tsx'
    'frontend/src/pages/notifications/Notifications.test.tsx'
    'frontend/src/pages/notifications/Notifications.tsx'
    'frontend/src/pages/profile/AccountSecurity.tsx'
    'frontend/src/pages/profile/Profile.test.tsx'
    'frontend/src/pages/profile/Profile.tsx'
    'frontend/src/pages/recommendation/CropRecommendation.tsx'
    'frontend/src/pages/recommendation/DiseaseDetection.test.tsx'
    'frontend/src/pages/recommendation/DiseaseDetection.tsx'
    'frontend/src/pages/recommendation/FertilizerRecommendation.tsx'
    'frontend/src/pages/recommendation/MoisturePrediction.tsx'
    'frontend/src/pages/recommendation/PriceForecasting.test.tsx'
    'frontend/src/pages/recommendation/PriceForecasting.tsx'
    'frontend/src/pages/recommendation/RegionalIntelligence.test.tsx'
    'frontend/src/pages/recommendation/YieldPrediction.tsx'
    'frontend/src/pages/weather/Weather.test.tsx'
    'frontend/src/pages/weather/Weather.tsx'
    'frontend/src/product.css'
    'frontend/src/routes/AppRoutes.test.tsx'
    'frontend/src/routes/AppRoutes.tsx'
    'frontend/src/routes/ProtectedRoutes.tsx'
    'frontend/src/services/adminService.ts'
    'frontend/src/services/api.ts'
    'frontend/src/services/authService.ts'
    'frontend/src/services/diseaseService.test.ts'
    'frontend/src/services/diseaseService.ts'
    'frontend/src/services/fieldService.ts'
    'frontend/src/services/mandiService.ts'
    'frontend/src/services/mapService.ts'
    'frontend/src/services/regionalIntelligenceService.ts'
    'frontend/src/types/mandi.ts'
    'frontend/src/types/platform.ts'
)
# Only after explicit approval and review of the listed paths:
git add -- $paths
git diff --cached --name-only
git diff --cached --check
git diff --cached --stat
git diff --cached
# After reviewing and confirming this group contains only approved files:
# git commit -m "feat(frontend): finish Living Terrain brand and public experience"
```

## Group 6: Release infrastructure and owner tooling (22 paths)

Proposed commit: `chore(release): prepare guarded local and production orchestration`

```powershell
$paths = @(
    'backend/Dockerfile.production'
    'backend/Dockerfile.production.dockerignore'
    'frontend/Dockerfile.production'
    'frontend/Dockerfile.production.dockerignore'
    'frontend/nginx.production.conf'
    'infrastructure/production/.env.example'
    'infrastructure/production/README.md'
    'infrastructure/production/compose.yaml'
    'infrastructure/production/krishinect-mandi-sync.service'
    'infrastructure/production/krishinect-mandi-sync.timer'
    'scripts/generate_brand_assets.py'
    'scripts/local_release_db.py'
    'scripts/migrate_disposable_auth_014.ps1'
    'scripts/prepare_india_mandi_transfer.py'
    'scripts/probe_mandi_ogd.py'
    'scripts/read_batch_a_database.py'
    'scripts/start_live_provider_acceptance.ps1'
    'scripts/start_local_release_candidate.py'
    'scripts/start_post_claude_browser.ps1'
    'scripts/verify_disposable_integration.ps1'
    'scripts/verify_india_mandi_disposable.py'
    'scripts/verify_mandi_knowledge_disposable.ps1'
)
# Only after explicit approval and review of the listed paths:
git add -- $paths
git diff --cached --name-only
git diff --cached --check
git diff --cached --stat
git diff --cached
# After reviewing and confirming this group contains only approved files:
# git commit -m "chore(release): prepare guarded local and production orchestration"
```

## Group 7: Engineering records and repository hygiene (43 paths)

Proposed commit: `docs: reconcile release acceptance and engineering handoff`

```powershell
$paths = @(
    '.gitignore'
    'README.md'
    'docs/api-documentation.md'
    'docs/architecture.md'
    'docs/deployment-guide.md'
    'docs/engineering/ADMIN_REQUIREMENTS.md'
    'docs/engineering/AGRICULTURAL_KNOWLEDGE_GOVERNANCE_CLOSURE.md'
    'docs/engineering/ARCHITECTURE_DECISIONS.md'
    'docs/engineering/AUTHENTICATION_AND_GOOGLE_OAUTH_COMPLETION.md'
    'docs/engineering/BATCH_A_FUNCTIONAL_CLOSURE.md'
    'docs/engineering/BRAND_IDENTITY.md'
    'docs/engineering/DEVELOPMENT_HANDOFF.md'
    'docs/engineering/EXECUTION_PLAN.md'
    'docs/engineering/FINAL_COMPREHENSIVE_PROJECT_AUDIT.md'
    'docs/engineering/FINAL_CONSOLIDATED_ACCEPTANCE_PLAN.md'
    'docs/engineering/FINAL_RELEASE_EXECUTION_ROADMAP.md'
    'docs/engineering/FINAL_RELEASE_SCOPED_COMMIT_PLAN.md'
    'docs/engineering/FINAL_REMAINING_TASK_REGISTER.md'
    'docs/engineering/FRONTEND_ASSET_PROVENANCE.md'
    'docs/engineering/FRONTEND_DESIGN_AND_UX_MASTER.md'
    'docs/engineering/FRONTEND_TRANSFORMATION_PLAN.md'
    'docs/engineering/FRONTEND_VISUAL_ACCEPTANCE_REPORT.md'
    'docs/engineering/IMPLEMENTATION_LOG.md'
    'docs/engineering/KNOWLEDGE_CATALOGUE_EXPANSION.md'
    'docs/engineering/LIVING_TERRAIN_DESIGN_SYSTEM.md'
    'docs/engineering/LOCAL_INTEGRATED_RELEASE_CANDIDATE.md'
    'docs/engineering/M01_M05_BROWSER_ACCEPTANCE.md'
    'docs/engineering/M03_PLATFORM_INTEGRATION_ACCEPTANCE.md'
    'docs/engineering/MANDI_DAILY_SYNC_FEASIBILITY.md'
    'docs/engineering/MANDI_DAILY_SYNC_IMPLEMENTATION.md'
    'docs/engineering/MANDI_INTELLIGENCE_CLOSURE.md'
    'docs/engineering/MANDI_SECONDARY_PROVIDER_QUALIFICATION.md'
    'docs/engineering/NON_ML_FUNCTIONAL_COMPLETION_SPRINT.md'
    'docs/engineering/OVERNIGHT_EXECUTION_REPORT.md'
    'docs/engineering/OVERNIGHT_SCOPED_COMMIT_REVIEW.md'
    'docs/engineering/POST_CLAUDE_BROWSER_ACCEPTANCE.md'
    'docs/engineering/POST_CLAUDE_INTEGRATION_AUDIT.md'
    'docs/engineering/PREMIUM_FRONTEND_PRODUCT_AUDIT.md'
    'docs/engineering/PRODUCTION_READINESS.md'
    'docs/engineering/R04_M03_CONTINUATION_HANDOFF.md'
    'docs/engineering/R04_M04_M06_CONTINUATION_HANDOFF.md'
    'docs/engineering/TESTING_STRATEGY.md'
    'docs/gis-module.md'
)
# Only after explicit approval and review of the listed paths:
git add -- $paths
git diff --cached --name-only
git diff --cached --check
git diff --cached --stat
git diff --cached
# After reviewing and confirming this group contains only approved files:
# git commit -m "docs: reconcile release acceptance and engineering handoff"
```

## Final publication and inventory update - 29 December 2026 IST

Owner confirmed both 104-case warning-strict integration passes; development publication PASS, read-only readback confirmed 30,341 official plus five legacy observations and 35 knowledge resources. No repeat imports. All 357 paths in the above arrays match git status --porcelain=v1 -uall (zero missing/unplanned), HEAD 776e68f, index empty. Tracked diff whitespace check passed; staged checks remain mandatory for untracked files. Keep the private transfer, backup and publication helper/evidence outside the repository. This is not approval to publish derived ML artifacts: existing rights gates apply to Groups 1-3 and any public assets; hold unapproved outputs from staging/push. No Git writes. CI/CD workflow directory is absent; CI setup and production security/rights/activation gates remain future tasks.

## Owner-approved source-first commit procedure

Owner approved scoped local commits following verified development publication. Git metadata remains read-only to the managed agent; owner-side PowerShell helper and exact reviewed path manifest are outside Git at `D:\workspace\krishinect-local-release-private\commit-release-group-v1.ps1` and `release-commit-groups-v1.json` (manifest SHA-256 `bb70a974d8fb5f4578bdaf5b64a347bacf12aa2b168f645b522c17d275fca8b0`). The original arrays above document all 357 changed/untracked paths; the effective reviewed manifest stages 339, preserves 18 private-research paths locally, and supersedes the original arrays for actual commit execution. Group counts: 17, 28, 45, 74, 110, 22, 43. The approved source-first preparation keeps the original M04 notebook and generated M04/M06 reports out of these commits pending separate distribution review; manifests containing hashes and authored attribution/model-card documentation remain. No raw datasets, training binaries, private previews or secrets added. Existing previously tracked M01 binary remains a separate public-release rights question; no history rewrite. Public push still requires distinct approval and eligibility review.

For each group, execute the helper with `-Group 1` through `-Group 7` sequentially. It checks exact baseline/ancestry, the path manifest hash, exact index scope, staged whitespace, displays the full staged diff and asks for explicit stage/commit confirmations. If a group is already staged, use its same group number and `-ReviewStaged` after resolving defects. Final group checks exactly the held paths remain. No push command in helper. Syntax and read-only group 1 preflight passed. No Git writes by agent. Three newly created text files had only an extra EOF blank line removed: `docs/engineering/FRONTEND_TRANSFORMATION_PLAN.md`, `ml-services/price-forecasting/reports/M06_V21_FINAL_QUALIFICATION.md`, `ml-services/price-forecasting/src/build_history.py`. No logic change or test rerun.

Intentionally held paths (all preserved locally):
- `ml-services/yield-prediction/notebooks/M04_Yield_EndToEnd.ipynb`
- `ml-services/yield-prediction/reports/export/feature_schema.json`
- `ml-services/yield-prediction/reports/export/manifest.json`
- `ml-services/yield-prediction/reports/export/model_metadata.json`
- `ml-services/yield-prediction/reports/final_completed.json`
- `ml-services/yield-prediction/reports/plots/feature_importance.csv`
- `ml-services/yield-prediction/reports/plots/feature_importance.png`
- `ml-services/yield-prediction/reports/run_identity.json`
- `ml-services/yield-prediction/reports/selection.json`
- `ml-services/yield-prediction/reports/test_metrics.json`
- `ml-services/yield-prediction/reports/validation_comparison.json`
- `ml-services/price-forecasting/reports/V1_ARCHIVE_VERIFICATION.json`
- `ml-services/price-forecasting/reports/annual_source_audit.json`
- `ml-services/price-forecasting/reports/provisional_preflight.json`
- `ml-services/price-forecasting/reports/source_parity.json`
- `ml-services/price-forecasting/reports/source_reconciliation_2025.json`
- `ml-services/price-forecasting/reports/source_reconciliation_2025_details.json`
- `ml-services/price-forecasting/reports/source_reverification.json`

Group 1 owner staging exposed CRLF bytes in hash-pinned M04 files explicitly marked `-text`. The actual staged whitespace check passed when CR was interpreted as a valid line ending; no actual trailing spaces remained. Scoped `.gitattributes` rules now specify `cr-at-eol` alongside `blank-at-eol`, `blank-at-eof`, and `space-before-tab` for the affected text paths only, retaining exact-byte treatment and all substantive whitespace checks. No global Git configuration changes or payload modifications. All seven checked pinned staged source/metadata payload hashes match the existing upload manifest; its README hash differs from the subsequently edited repository README (pre-existing, not changed here; original upload manifest is historical and is not reissued). Owner must restage only `ml-services/yield-prediction/.gitattributes` and resume Group 1 with `-ReviewStaged`. Actual managed read-only `git diff --cached --check` passed after the attribute correction; no Git writes.
