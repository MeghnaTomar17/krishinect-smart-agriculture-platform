# Consolidated M01–M05 browser acceptance — 28 December 2026 IST

**Status: database and final frontend automated acceptance passed; real-account browser acceptance pending.** Owner confirmed 99 warning-strict integration tests passed twice (161.24s / 171.43s), zero failures, errors, skips; identity and mutation gates passed and process-local secrets were cleared. Do not rerun the database suite for this frontend-only corrective pass. Overall platform and G3 remain open (M06 not integrated). No development or production database, external weather provider, live mandi ingestion, model training or held-out evaluation. Use this single workflow now; earlier PC/D/Y/I documents remain historical evidence and additional detail, not separate startup instructions.

## 1. Automated verification accepted — owner evidence

Owner final run: Vitest **72/72 passed across 20/20 files in 14.79s**; TypeScript passed; ESLint passed with zero warnings; production build passed in 2.40s. Main JavaScript decreased from 565.48 KB to 285.14 KB (49.57% reduction); gzipped main from 170.90 KB to 89.67 KB (47.53% reduction). Route-level lazy chunks generated successfully; previous oversized chunk warning absent. Non-blocking jsdom canvas diagnostic remains. Both original disease tests and all five new lifecycle regression tests passed in the complete suite. Database acceptance remains complete (99/99 twice, 161.24s and 171.43s, zero failures/errors/skips). Do not rerun either completed suite unless subsequent relevant changes warrant it. No additional optimizations or application changes before browser acceptance.

## 2. Guarded startup (seven terminals; no database test rerun)

Leave the existing PostgreSQL instance running on 55433. Stop only your old app/model processes in their original terminals. Check no unidentified listener on app ports before starting:

```powershell
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
  Where-Object LocalPort -in @(5173,8000,8001,8002,8003,8004,8005) |
  Select-Object LocalAddress,LocalPort,OwningProcess
```

### Terminal 1 — M01

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform\ml-services\crop-recommendation'
$env:PYTHONPATH = Join-Path $PWD 'src'
$env:CROP_MODEL_ARTIFACT_DIR = Join-Path $PWD 'artifacts/crop-recommendation'
try {
  if ((Get-FileHash -LiteralPath (Join-Path $env:CROP_MODEL_ARTIFACT_DIR 'model.joblib') -Algorithm SHA256).Hash -ne 'CA088012F1A7D7CA19C1C4D4066CA100E6D6004C8296AEef4F30B3B46184311E') { throw 'M01 artifact mismatch' }
  & ..\..\.venv\Scripts\python.exe -m uvicorn crop_recommendation.api.app:app --host 127.0.0.1 --port 8001
} finally { Remove-Item Env:PYTHONPATH,Env:CROP_MODEL_ARTIFACT_DIR -ErrorAction SilentlyContinue }
```

### Terminal 2 — M02

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform\ml-services\fertilizer-recommendation'
if ((Get-FileHash -LiteralPath 'artifacts/final_model/fertilizer_recommendation_pipeline.joblib' -Algorithm SHA256).Hash -ne 'D4B13B0453A3949415948671CEA4E7D888A4FB8B47D8311A39F120C7DB542850') { throw 'M02 artifact mismatch' }
& ..\..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8002
```

### Terminal 3 — M03

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform\ml-services\disease-detection'
$env:PYTHONPATH = "$PWD\src;$(Resolve-Path '..\..\.venv\Lib\site-packages')"
try { & .\.venv\Scripts\python.exe -m uvicorn service:app --host 127.0.0.1 --port 8003 } finally { Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue }
```

### Terminal 4 — M04

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform\ml-services\yield-prediction'
& .\.venv\Scripts\python.exe -m uvicorn service:app --app-dir src --host 127.0.0.1 --port 8004 --workers 1
```

### Terminal 5 — M05

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform'
& .\.venv\Scripts\python.exe -m uvicorn service:app --app-dir ml-services/irrigation-engine/src --host 127.0.0.1 --port 8005 --workers 1
```

### Terminal 6 — verify all service readiness; guarded backend and tagged test accounts

```powershell
$ErrorActionPreference = 'Stop'
foreach ($port in @(8001,8003,8004,8005)) {
  if ((Invoke-RestMethod "http://127.0.0.1:$port/health/ready").status -ne 'ready') { throw "ML service $port not ready" }
}
$m02 = Invoke-RestMethod 'http://127.0.0.1:8002/health'
if ($m02.status -ne 'healthy' -or -not $m02.model_loaded) { throw 'M02 not ready' }
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform'
& .\scripts\start_post_claude_browser.ps1 -CreateAcceptanceFixtures
```

Enter dedicated disposable-role password and four distinct temporary account passwords privately. Script checks exact parsed and actual read-only identity (127.0.0.1:55433/krishinect_test_disposable, krishinect_test, PG18.4/PostGIS3.6.2), migration 011, mutation gates, and loopback ML URLs. It creates uniquely tagged farmer A, farmer B, buyer, admin, synthetic market and knowledge fixtures; never modifies existing owner records. Weather disabled, memory email only, temporary uploads. Note emails and tag privately; don't share credentials. If startup fails, stop and report tag; no cleanup/truncation or development DB substitution.

### Terminal 7 — frontend

```powershell
$ErrorActionPreference = 'Stop'
if ((Invoke-RestMethod 'http://127.0.0.1:8000/ready').status -ne 'ready') { throw 'Backend not ready' }
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform\frontend'
$env:VITE_API_URL = 'http://127.0.0.1:8000'
try { npm run dev -- --host 127.0.0.1 --port 5173 --strictPort } finally { Remove-Item Env:VITE_API_URL -ErrorAction SilentlyContinue }
```

Use `http://127.0.0.1:5173` consistently. Use separate browser profiles for A, B, buyer, admin and signed-out visitor; private windows in one profile can share cookies. Open DevTools Network to capture actual method/status, model version and `X-Prediction-History-Status` (not cookies/tokens). Stay below 20 prediction/support requests per minute per farmer, wait if 429; do not change rate limits. Browser dev rendering exercises React Strict Mode, while the separate production build confirms chunk optimization.

## 3. One acceptance sequence

| ID | Owner action | Required actual evidence |
|---|---|---|
| B01 | Login four roles in separate profiles, see correct dashboard, reload deep link, logout/login buyer; visitor public marketplace | Session persistence, refresh/`users/me` successful, no stale redirect or token in persistent browser storage, correct role-specific navigation. Lazy navigation displays loading when needed; shell remains available. |
| B02 | Farmer A creates tagged farm, polygon field and crop cycle/soil/activity; use four points (lat/lon) 18.5200/73.8500, 18.5200/73.8510, 18.5210/73.8510, 18.5210/73.8500, attach farm | Persisted boundary and area approx 1.17 ha, field/map/analytics agree within rounding, timeline reload, private owner scope; B cannot access A's field. Preserve field ID privately. |
| B03 | A edits same field in two tabs; save first and then second stale edit; create a separate invalid bow-tie polygon | Valid first revision persisted, stale 409, invalid geometry rejected, no incorrect write; use valid active polygon for ML checks. |
| M01 | A opens Crop recommendation, links tagged field, input N=90 P=42 K=43 temperature=25.6 humidity=82 pH=6.5 rainfall=203 | Actual top prediction, confidence, version; historical reference Rice 69.7% v1.0.0 (record actual, not historical value as new evidence). Response 200 and saved history link. |
| M02 | A opens Fertilizer recommendation, same field, Satara / Dark Brown / Wheat, N=100 P=45 K=45 pH=6.5 rainfall=500 temperature=15 | Actual fertilizer, confidence, version; historical reference 19:19:19 NPK 55.3% v1.0.0. 200, saved history. |
| M03 | Upload SHA-verified validation-only image described below, same field, explicitly set point inside polygon (18.5205,73.8505 if still inside after edit), run with Grad-CAM enabled and disabled | Preview, upload/progress, result/top-k/version, uncalibrated score, attention not diagnosis, saved location/classification only. Map marker and history reload, no raw image/filename/heatmap retained. Expected prior direct probe Apple scab ~79.56%, v1.0.0-candidate; record actual. Replace image, reject PDF/oversize, reject invalid/outside polygon geotag and check no history write. |
| M04 | Open Regional yield estimation; choose andaman and nicobar islands → nicobars → maize → rabi → 2017, same field | Network root support shows 7,500 combinations; cascade exposes only valid options, 200 estimate approximately 1.694 t/ha, 1.0.0-candidate. Restricted 2017–2022 historical regional estimate, no individual-farm promise/interval/current-season claim. Unsupported/invalid input rejected. |
| M05 | Open Next-day soil moisture estimation; use exported measured reference below, attest scope and link same field | Valid reference returns identical VWC (15.84% at display rounding), 3.0.0 persistence, deterministic untrained baseline. Unchecked scope/invalid input blocked; no irrigation amount, threshold, farm extrapolation or calibrated interval. |
| H01 | Reload field detail, prediction history, timeline and dashboards; navigate away/back and change M03 history filter/pagination | All five saved versions/results appear in owner history; no duplicated/gapped history or stale M03 response after field/page change. Field records are references, not farm-level validation of M04/M05. Unassigned result private to A. |
| R01 | Buyer/admin/visitor navigate directly to all five farmer routes; inspect actual authorization where feasible without exporting tokens. B tries A's field ID; A creates a separate archived field and checks rejection | Role route redirects, forbidden API 403 for authenticated wrong roles, anonymous 401, foreign field 404, archived 409; no upstream model call or saved history for forbidden requests. Do not claim direct HTTP status for UI-only redirects. Verify direct API denial via existing automated evidence separately if not exercised manually. |
| E01 | One service at a time, stop only its own terminal and attempt a valid normal request; then restart same command and check readiness | Controlled unavailable/error state, no new saved history, recover on restart. M04 selector failure may occur before prediction. Do not deliberately sabotage database to simulate save failures; confirm explicit save/not-saved feedback in code and tests if no observed natural failure. |
| P01 | A creates, publishes, edits and archives tagged listing; visitor discovers public active listing; buyer favorites/inquiries; A and buyer message and observe notifications; admin inspects tagged data | Persisted workflow, private location, unit-compatible filters, archived hidden from public but owner history preserved; role separation and participation. No unrelated global listings modified. |
| P02 | View tagged synthetic mandi entries, nearby filters, sources, analytics, disabled weather, knowledge query `krishinectfixture<tag>` and unique nonexistent term | Distinct market identities, unit/date/source/stale labels, radius/provenance, correct empty/insufficient evidence. No synthetic data described as live markets or agriculture advice; disabled weather clear. |
| U01 | At desktop, mobile ~390 px, short height and 200% zoom, navigate sidebar/public/ML/maps/marketplace; keyboard tab and visible focus, accessible loading/empty/error and deep links | Contrast UI-01/02, independent sidebar scroll UI-03, no blocking overflow, role leak, blank lazy route or inaccessible controls; record failures honestly. Not comprehensive accessibility certification/premium redesign. |

### M03 validation photo and M05 reference (read-only checks)

First validate the exact file from the existing frozen validation split, not the held-out test split. This file and digest were verified locally in the corrective pass:

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform\ml-services\disease-detection'
$image = Join-Path $PWD 'data/raw/plantvillage/raw/color/Apple___Apple_scab/0208f4eb-45a4-4399-904e-989ac2c6257c___FREC_Scab 3037.JPG'
if ((Get-FileHash -LiteralPath $image -Algorithm SHA256).Hash -ne '131DB5601B6B9BC4246A2F4FE3C9080C59F26D5FBA1EA6C5F92EAA5B61E5075F') { throw 'M03 validation reference mismatch' }
$image
```

M05 uses one already-exported reference for inference parity, not new holdout evaluation or a fabricated farm sensor value. `ml-services/irrigation-engine/experiments/v3-final-persistence/reference_predictions.json`, first probe: origin 2024-01-02, actual qualified measured local-day 50 cm VWC 15.8447916667, expected same value. Do not use it as live farm data or claim farm-level applicability. Respect original verified measurement scope and 72+ valid observations.

## 4. Record results and shutdown

Return each ID as PASS/FAIL/BLOCKED with brief actual observations, actual outputs/version, observed gateway HTTP status and upstream service log status only if genuinely correlated. Mark UI-only/automated-only checks separately. Use test fixture tag only, redact secrets and account identifiers, no screenshots of bearer tokens/cookies. Stop your own app/model processes using Ctrl+C in their original terminals; leave PostgreSQL running. Verify credentials/flags cleared and no unidentified listeners changed. Do not delete fixtures or uploads. No M06 change, no push. G1 current integrated acceptance remains open until actual browser verification; G2–G5 retain documented remaining product/release dependencies.

## Owner browser observation and M03 correction checkpoint

Owner confirmed all five intelligence reference predictions, M03 classification/Grad-CAM/save, field creation and consolidated history. OSM tiles rendered, but no M03 marker and default viewport. Implemented M03-specific reactive observation viewport/explicit pin asset, strict geotag extraction and popup/empty-state, current page/field scope, and no coincident draft overlay. No backend/model changes. Targeted 17/17 tests (3 files, 4.89s), TypeScript, scoped ESLint zero warnings passed. Actual saved geotag presence on original owner record remains unknown; no marker is correct for null coordinates. Retest steps in [M03_PLATFORM_INTEGRATION_ACCEPTANCE.md](M03_PLATFORM_INTEGRATION_ACCEPTANCE.md), section M03 observation map correction. Browser acceptance still open; no DB rerun, no commit/push.
