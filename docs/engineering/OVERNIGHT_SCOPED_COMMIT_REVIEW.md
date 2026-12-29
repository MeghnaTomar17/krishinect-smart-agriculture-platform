# Overnight scoped commit review

**Do not execute until owner reviews the working tree and actual acceptance evidence.** No Git writes or push were performed. These are explicit path inventories, not proof of release acceptance. Module artifacts, datasets, venvs, checkpoints, original executed working notebooks, raw predictions, local ZIPs and credentials remain excluded. The small aggregate feature-importance CSV/PNG are reproducibility reports, not raw data. Source-rights review remains separate for public redistribution; hold the affected module commit if rights are not cleared.

Start at repository root with an empty index. Run one block at a time. Inspect every full staged diff before executing its separate commit line. Stop on any unexpected path, secret, artifact, warning-strict failure or scope change. Do not push. The grouping does not require committing before owner acceptance.

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform'
git status --short --branch
git diff --check
git diff --cached --name-only
```

## 1-fixture-isolation (4 files)

```powershell
if (git diff --cached --name-only) { throw 'Index not empty; review first' }
git add -- `
  'backend/tests/conftest.py' `
  'backend/tests/test_governance.py' `
  'backend/tests/test_mandi_import.py' `
  'backend/tests/test_mandi.py'
if ($LASTEXITCODE -ne 0) { throw 'Staging failed' }
git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'Whitespace check failed' }
git diff --cached --name-only
git diff --cached --stat
git diff --cached
```

Only after reviewing and accepting this exact staged scope:

```powershell
git commit -m "test: isolate mandi and knowledge integration fixtures"
if ($LASTEXITCODE -ne 0) { throw 'Commit failed; stop' }
```

## 2-platform-weather-mandi (5 files)

```powershell
if (git diff --cached --name-only) { throw 'Index not empty; review first' }
git add -- `
  'backend/app/services/mandi_service.py' `
  'backend/app/services/weather_provider.py' `
  'backend/app/services/weather_service.py' `
  'backend/security_tests/test_platform_stabilization.py' `
  'backend/security_tests/test_weather_contracts.py'
if ($LASTEXITCODE -ne 0) { throw 'Staging failed' }
git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'Whitespace check failed' }
git diff --cached --name-only
git diff --cached --stat
git diff --cached
```

Only after reviewing and accepting this exact staged scope:

```powershell
git commit -m "fix: respect weather cache and literal mandi filters"
if ($LASTEXITCODE -ne 0) { throw 'Commit failed; stop' }
```

## 3-m04 (28 files)

```powershell
if (git diff --cached --name-only) { throw 'Index not empty; review first' }
git add -- `
  'ml-services/yield-prediction/.gitattributes' `
  'ml-services/yield-prediction/.gitignore' `
  'ml-services/yield-prediction/ATTRIBUTION_AND_LICENSE.md' `
  'ml-services/yield-prediction/DATASET_AUDIT.md' `
  'ml-services/yield-prediction/notebooks/M04_Yield_EndToEnd.ipynb' `
  'ml-services/yield-prediction/PACKAGE_MANIFEST.json' `
  'ml-services/yield-prediction/README.md' `
  'ml-services/yield-prediction/reports/COLAB_UPLOAD_README.md' `
  'ml-services/yield-prediction/reports/export/feature_schema.json' `
  'ml-services/yield-prediction/reports/export/manifest.json' `
  'ml-services/yield-prediction/reports/export/model_metadata.json' `
  'ml-services/yield-prediction/reports/final_completed.json' `
  'ml-services/yield-prediction/reports/MODEL_CARD.md' `
  'ml-services/yield-prediction/reports/plots/feature_importance.csv' `
  'ml-services/yield-prediction/reports/plots/feature_importance.png' `
  'ml-services/yield-prediction/reports/run_identity.json' `
  'ml-services/yield-prediction/reports/selection.json' `
  'ml-services/yield-prediction/reports/test_metrics.json' `
  'ml-services/yield-prediction/reports/validation_comparison.json' `
  'ml-services/yield-prediction/requirements-colab.txt' `
  'ml-services/yield-prediction/requirements-service.txt' `
  'ml-services/yield-prediction/src/m04_data.py' `
  'ml-services/yield-prediction/src/m04_train.py' `
  'ml-services/yield-prediction/src/service.py' `
  'ml-services/yield-prediction/tests/test_m04_helpers.py' `
  'ml-services/yield-prediction/tests/test_m04_service.py' `
  'ml-services/yield-prediction/verify_completed_run.py' `
  'ml-services/yield-prediction/verify_upload.py'
if ($LASTEXITCODE -ne 0) { throw 'Staging failed' }
git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'Whitespace check failed' }
git diff --cached --name-only
git diff --cached --stat
git diff --cached
```

Only after reviewing and accepting this exact staged scope:

```powershell
git commit -m "feat(ml): qualify historical regional yield inference"
if ($LASTEXITCODE -ne 0) { throw 'Commit failed; stop' }
```

## 4-m05 (26 files)

```powershell
if (git diff --cached --name-only) { throw 'Index not empty; review first' }
git add -- `
  'ml-services/irrigation-engine/.gitignore' `
  'ml-services/irrigation-engine/architecture.md' `
  'ml-services/irrigation-engine/ATTRIBUTION_AND_LICENSE.md' `
  'ml-services/irrigation-engine/INFERENCE_CONTRACT.md' `
  'ml-services/irrigation-engine/notebooks/M05_Irrigation_EndToEnd.ipynb' `
  'ml-services/irrigation-engine/README.md' `
  'ml-services/irrigation-engine/reports/FINAL_PERSISTENCE_PROTOCOL.md' `
  'ml-services/irrigation-engine/reports/MODEL_CARD.md' `
  'ml-services/irrigation-engine/reports/RESIDUAL_V2_PROTOCOL.md' `
  'ml-services/irrigation-engine/reports/source_audit.json' `
  'ml-services/irrigation-engine/reports/standalone_qualification.json' `
  'ml-services/irrigation-engine/requirements-colab.txt' `
  'ml-services/irrigation-engine/requirements-service.txt' `
  'ml-services/irrigation-engine/source_manifest.json' `
  'ml-services/irrigation-engine/src/final_persistence.py' `
  'ml-services/irrigation-engine/src/moisture_data.py' `
  'ml-services/irrigation-engine/src/preflight.py' `
  'ml-services/irrigation-engine/src/prepare_residual_v2.py' `
  'ml-services/irrigation-engine/src/residual_v2.py' `
  'ml-services/irrigation-engine/src/service.py' `
  'ml-services/irrigation-engine/src/verify_completed_m05.py' `
  'ml-services/irrigation-engine/tests/test_final_persistence.py' `
  'ml-services/irrigation-engine/tests/test_m05_service.py' `
  'ml-services/irrigation-engine/tests/test_moisture_data.py' `
  'ml-services/irrigation-engine/tests/test_residual_v2.py' `
  'ml-services/irrigation-engine/verify_package.py'
if ($LASTEXITCODE -ne 0) { throw 'Staging failed' }
git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'Whitespace check failed' }
git diff --cached --name-only
git diff --cached --stat
git diff --cached
```

Only after reviewing and accepting this exact staged scope:

```powershell
git commit -m "feat(ml): qualify measured-site persistence baseline"
if ($LASTEXITCODE -ne 0) { throw 'Commit failed; stop' }
```

## 5-m06 (29 files)

```powershell
if (git diff --cached --name-only) { throw 'Index not empty; review first' }
git add -- `
  'ml-services/price-forecasting/.gitignore' `
  'ml-services/price-forecasting/ATTRIBUTION_AND_LICENSE.md' `
  'ml-services/price-forecasting/notebooks/M06_Mandi_Price_Forecast_EndToEnd_V2.ipynb' `
  'ml-services/price-forecasting/notebooks/M06_Mandi_Price_Forecast_EndToEnd.ipynb' `
  'ml-services/price-forecasting/README_V2.md' `
  'ml-services/price-forecasting/README.md' `
  'ml-services/price-forecasting/reports/annual_source_audit.json' `
  'ml-services/price-forecasting/reports/provisional_preflight.json' `
  'ml-services/price-forecasting/reports/source_parity.json' `
  'ml-services/price-forecasting/reports/SOURCE_QUALIFICATION_REVIEW.md' `
  'ml-services/price-forecasting/reports/V1_ARCHIVE_VERIFICATION.json' `
  'ml-services/price-forecasting/reports/V2_CHECKPOINT.md' `
  'ml-services/price-forecasting/reports/V2_PROTOCOL.md' `
  'ml-services/price-forecasting/requirements-colab.txt' `
  'ml-services/price-forecasting/requirements-v2-colab.txt' `
  'ml-services/price-forecasting/source_manifest.json' `
  'ml-services/price-forecasting/src/audit_source.py' `
  'ml-services/price-forecasting/src/build_v2_package.py' `
  'ml-services/price-forecasting/src/diagnostic_preflight.py' `
  'ml-services/price-forecasting/src/expanded_data.py' `
  'ml-services/price-forecasting/src/forecast_data.py' `
  'ml-services/price-forecasting/src/qualified_preflight.py' `
  'ml-services/price-forecasting/src/qualify_holdout_v2.py' `
  'ml-services/price-forecasting/src/source_parity.py' `
  'ml-services/price-forecasting/src/train_v2.py' `
  'ml-services/price-forecasting/src/verify_v1.py' `
  'ml-services/price-forecasting/tests/test_expanded_v2.py' `
  'ml-services/price-forecasting/tests/test_forecast_data.py' `
  'ml-services/price-forecasting/verify_package.py'
if ($LASTEXITCODE -ne 0) { throw 'Staging failed' }
git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'Whitespace check failed' }
git diff --cached --name-only
git diff --cached --stat
git diff --cached
```

Only after reviewing and accepting this exact staged scope:

```powershell
git commit -m "feat(ml): prepare gated mandi forecast expansion"
if ($LASTEXITCODE -ne 0) { throw 'Commit failed; stop' }
```

## 6-platform-ml (37 files)

```powershell
if (git diff --cached --name-only) { throw 'Index not empty; review first' }
git add -- `
  'backend/.env.example' `
  'backend/app/ai_modules/disease_detection/class_contract.py' `
  'backend/app/ai_modules/disease_detection/client.py' `
  'backend/app/ai_modules/regional_intelligence.py' `
  'backend/app/core/config.py' `
  'backend/app/core/errors.py' `
  'backend/app/main.py' `
  'backend/app/routers/disease_detection.py' `
  'backend/app/routers/regional_intelligence.py' `
  'backend/app/schemas/disease_detection.py' `
  'backend/app/schemas/regional_intelligence.py' `
  'backend/app/services/prediction_history.py' `
  'backend/requirements.txt' `
  'backend/security_tests/test_disease_detection.py' `
  'backend/security_tests/test_regional_intelligence.py' `
  'backend/tests/test_disease_detection.py' `
  'backend/tests/test_regional_intelligence.py' `
  'frontend/src/components/fields/IntelligenceHistory.tsx' `
  'frontend/src/components/fields/PredictionList.tsx' `
  'frontend/src/components/maps/MapContainer.tsx' `
  'frontend/src/components/maps/MapContainer.test.tsx' `
  'frontend/src/layouts/DashboardLayout.tsx' `
  'frontend/src/pages/dashboard/FarmerDashboard.tsx' `
  'frontend/src/pages/farms/FieldDetail.tsx' `
  'frontend/src/pages/recommendation/DiseaseDetection.test.tsx' `
  'frontend/src/pages/recommendation/DiseaseDetection.tsx' `
  'frontend/src/pages/recommendation/MoisturePrediction.tsx' `
  'frontend/src/pages/recommendation/RegionalIntelligence.test.tsx' `
  'frontend/src/pages/recommendation/YieldPrediction.tsx' `
  'frontend/src/routes/AppRoutes.test.tsx' `
  'frontend/src/routes/AppRoutes.tsx' `
  'frontend/src/services/diseaseService.test.ts' `
  'frontend/src/services/diseaseService.ts' `
  'frontend/src/services/fieldService.ts' `
  'frontend/src/services/regionalIntelligenceService.ts' `
  'scripts/start_post_claude_browser.ps1' `
  'scripts/verify_disposable_integration.ps1'
if ($LASTEXITCODE -ne 0) { throw 'Staging failed' }
git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'Whitespace check failed' }
git diff --cached --name-only
git diff --cached --stat
git diff --cached
```

Only after reviewing and accepting this exact staged scope:

```powershell
git commit -m "feat: integrate qualified disease yield and moisture services"
if ($LASTEXITCODE -ne 0) { throw 'Commit failed; stop' }
```

## 7-engineering-docs (20 files)

```powershell
if (git diff --cached --name-only) { throw 'Index not empty; review first' }
git add -- `
  'docs/api-documentation.md' `
  'docs/architecture.md' `
  'docs/deployment-guide.md' `
  'docs/engineering/ARCHITECTURE_DECISIONS.md' `
  'docs/engineering/DEVELOPMENT_HANDOFF.md' `
  'docs/engineering/EXECUTION_PLAN.md' `
  'docs/engineering/FRONTEND_DESIGN_AND_UX_MASTER.md' `
  'docs/engineering/IMPLEMENTATION_LOG.md' `
  'docs/engineering/M01_M05_BROWSER_ACCEPTANCE.md' `
  'docs/engineering/M03_PLATFORM_INTEGRATION_ACCEPTANCE.md' `
  'docs/engineering/OVERNIGHT_EXECUTION_REPORT.md' `
  'docs/engineering/OVERNIGHT_SCOPED_COMMIT_REVIEW.md' `
  'docs/engineering/POST_CLAUDE_BROWSER_ACCEPTANCE.md' `
  'docs/engineering/POST_CLAUDE_INTEGRATION_AUDIT.md' `
  'docs/engineering/PRODUCTION_READINESS.md' `
  'docs/engineering/R04_M03_CONTINUATION_HANDOFF.md' `
  'docs/engineering/R04_M04_M06_CONTINUATION_HANDOFF.md' `
  'docs/engineering/TESTING_STRATEGY.md' `
  'docs/gis-module.md' `
  'README.md'
if ($LASTEXITCODE -ne 0) { throw 'Staging failed' }
git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'Whitespace check failed' }
git diff --cached --name-only
git diff --cached --stat
git diff --cached
```

Only after reviewing and accepting this exact staged scope:

```powershell
git commit -m "docs: record overnight verification and outstanding acceptance gates"
if ($LASTEXITCODE -ne 0) { throw 'Commit failed; stop' }
```

## Final verification

```powershell
git status --short --branch
git diff --check
git diff --cached --name-only
git log -8 --oneline
```

No push until separately authorized. If source rights or tests remain unresolved, leave those groups uncommitted. Do not use blanket staging or alter Git history.
