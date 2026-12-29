# M03 platform integration checkpoint — 28 December 2026 IST

Baseline main 776e68f; prior M04–M06 working changes are outside this task. Scope F01–F27 and R00–R10 unchanged. M03 standalone export and checkpoints, datasets and original reports preserved. No model fitting, held-out evaluation, database access, commits or push. R08 M03 implementation is partial acceptance, G3/G4 remain open.

## Implemented contract

- Farmer-only `POST /api/v1/disease-detection?include_gradcam=true` (default), existing prediction rate limiter and private service `ML_DISEASE_DETECTION_URL` (default loopback port 8003).
- Multipart `file` required; optional `field_id` UUID and paired finite `latitude`/`longitude` (WGS84). JPEG/PNG/WebP only, actual decoded image, single frame, 5 MiB file / 5 MiB + 64 KiB whole request, 16 million pixels, bounded input read and concurrency. Multipart parser may temporarily spool files; no permanent media, original filename, EXIF extraction or persisted Grad-CAM. No raw location sent to inference.
- Foreign/missing fields return 404, archived fields 409, invalid/outside location or point-only field with geotag 422; polygon boundary included by ST_Covers. Explicit coordinates without field allowed. Field ownership and containment rechecked under lock before writing. No schema change: existing M03-compatible prediction_records and timeline. Successful classification returns pinned version, top three, uncalibrated score, four limitations and optional validated 128x128 grayscale Grad-CAM. History saves classification, dimensions, byte count and explicit location, not images. Response no-store and existing saved/not_saved headers; failure to save is distinguished from failure to classify. Service unavailable 503; invalid upstream contract 502; user image invalid 422, oversize 413, unauthenticated 401 and wrong role 403.
- Farmer route `/disease-detection`, sidebar/dashboard/field link, preview and replacement, upload progress, classification and optional attention, owner-scoped paginated history and geotag markers in dedicated observation map, numerical location entry, explicit approved knowledge search with insufficient-evidence state. Map tiles use existing external provider; opening map can disclose viewed area. No fabricated advice, treatment or diagnosis guarantee. Map shows current history page; no global heatmap or automatic EXIF location. Existing master premium UX and real corpus work remain open.
- Backend code: `app/routers/disease_detection.py`, `app/schemas/disease_detection.py`, `app/ai_modules/disease_detection/{client,class_contract}.py`, `app/services/prediction_history.py`, main/settings/errors and requirements. Frontend: `src/pages/recommendation/DiseaseDetection.tsx`, `src/services/diseaseService.ts`, routes/layout/dashboard/field detail/list/service. New tests: backend `security_tests/test_disease_detection.py`, `tests/test_disease_detection.py`, frontend `src/pages/recommendation/DiseaseDetection.test.tsx`.

## Verification actually recorded

| Check | Current evidence |
|---|---|
| New M03 backend boundary tests | 21 passed / 0 failed / 0 skipped, warning-strict, 8.70s |
| Full backend security | 132 passed / 0 failed / 2 skipped, warning-strict, 11.12s; includes new 21; existing managed-Windows async skips (`test_safe_errors.py`, `test_upload_validation.py`) |
| Database integration | 97 collected (95 previous + 2 new); all 97 execution blocked pending process-local credentials and verified safety gates. Prior 95-pass runs are historical only. |
| TypeScript | `tsc --noEmit -p tsconfig.json` completed successfully before lint launched; minor final stale knowledge-response guard added afterward, not rechecked |
| Frontend unit suite, ESLint, production build | Final results unavailable; execution auto-review denied after detecting unsolicited Visual Studio telemetry to untrusted endpoint, payload unknown. No bypass attempted. Three new UI tests authored, not accepted. Initial build exposed ES target `replaceAll` mismatch corrected to regex replacement; final build not verified. |
| Actual qualified model HTTP ASGI parity | Existing CPU venv + root dependencies; frozen SHA-verified validation image; readiness HTTP 200, metadata best epoch 18, direct and adapter responses exactly equal with Grad-CAM false/true, both HTTP 200. Apple___Apple_scab, confidence 0.795601487159729, 1.0.0-candidate. Existing TorchScript FutureWarning observed. ASGI result supplemented by actual loopback socket verification below; not a real-account gateway test. |
| Actual loopback service | Uvicorn PID 35172 on 127.0.0.1:8003; three readiness GET 200 and two real adapter POST 200 (Grad-CAM false/true), exact same class, score and version, confirmed actual service-log status correlation. Server stopped cleanly. |
| Browser / authenticated gateway acceptance | Pending; no actual database or authenticated real browser session accessed. |

## Owner-side completion

1. Use a fresh local PowerShell at repository root. The existing `scripts/verify_disposable_integration.ps1` now expects 97 tests; it verifies parsed URL and actual read-only server identity PostgreSQL 18.4/PostGIS 3.6.2, 127.0.0.1:55433/krishinect_test_disposable, role krishinect_test, before enabling mutation gates and runs two warning-strict passes with exact JUnit counts. Credentials prompted securely and cleared. Never substitute development DB.

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform'
& .\scripts\verify_disposable_integration.ps1
```

2. Owner-local frontend checks after inspecting and disabling unrelated external telemetry in their own environment (do not authorize unknown payload disclosure):

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform\frontend'
npm test
npx tsc --noEmit -p tsconfig.json
npm run lint
npm run build
```

3. Start M03 in a separate terminal only if 8003 is free; existing documented CPU venv includes torch and root venv includes FastAPI. No training or export changes.

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform\ml-services\disease-detection'
Get-NetTCPConnection -LocalPort 8003 -State Listen -ErrorAction SilentlyContinue
# Stop here if an unidentified process is listening.
$env:PYTHONPATH = "$PWD\src;$(Resolve-Path '..\..\.venv\Lib\site-packages')"
try { & .\.venv\Scripts\python.exe -m uvicorn service:app --host 127.0.0.1 --port 8003 } finally { Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue }
```

4. In fresh terminals follow `POST_CLAUDE_BROWSER_ACCEPTANCE.md` guarded backend/frontend startup, preferably existing disposable accounts; set `ML_DISEASE_DETECTION_URL=http://127.0.0.1:8003` in backend shell before guarded startup, clear on exit. Check `Invoke-RestMethod http://127.0.0.1:8003/health/ready` and `/metadata`; do not start model service publicly. Never print tokens or database URLs. Use validation-only image, not held-out data.

| Check | Required browser evidence |
|---|---|
| D01 | Farmer login, reload, navigation from sidebar/dashboard, field page link. Buyer/admin cannot open protected screen; anonymous API 401, buyer/admin API 403; no service call. |
| D02 | Valid JPEG/PNG/WebP preview and replace; invalid/oversized rejected; visible progress; live POST 200 and model version, class, top three and score limitations; correlate actual M03 log only when seen. |
| D03 | Grad-CAM on/off; attention described correctly, no diagnosis claims. |
| D04 | Own active polygon, choose inside point (including boundary), record saved, history/timeline and map markers after reload; unassigned optional coordinate; no original filename/media/EXIF/heatmap persisted. |
| D05 | Outside polygon and point-only geotag rejected 422; foreign id 404, archived 409; other farmer cannot read saved id/history; no mutation on rejection. |
| D06 | Stop own M03 process; prediction returns 503, clear error, no new history; restart and readiness restored. If history write fails, result remains with explicit not-saved status (do not sabotage database to produce this). |
| D07 | Approved knowledge result with source where corpus supports it; otherwise honest insufficient evidence; responsive/keyboard and marker UI check. No remote tiles unless deliberately opening map. |

Record only actual per-case evidence. Stop own processes in original terminals, leave PostgreSQL running, clear process-local secrets. Do not approve M03 platform acceptance until both current DB passes, frontend checks and browser evidence are received. M04–M06 pending independent integration; R04/G3 open and no broader release implied.

## Overnight acceptance update — 28 December 2026 IST

Supersedes prior 97-case command count: owner reported 93/4 on 97, corrected unrelated corpus/mandi fixture assumptions without touching persistent data, and added two M04/M05 DB cases. Current 99 collected, not executed. Current warning-strict backend security 161 passed, 2 managed-Windows skips; final TypeScript no-emit passed after stale-response guard and M04/M05 changes. Guarded startup now itself pins M03–M05 URLs alongside M01/M02. Follow OVERNIGHT_EXECUTION_REPORT.md for current commands and additional acceptance. Actual D01–D07 browser evidence still pending; no G1/G2/G3 acceptance change.

### Current owner acceptance update — 28 December 2026 IST

The updated 99-case integration suite passed twice on verified disposable PostgreSQL 18.4/PostGIS 3.6.2: 99 in 161.24s and 99 in 171.43s, zero failures/errors/skips, gates and credential cleanup confirmed by owner. All four prior fixture failures resolved. M03 history cleanup and lazy-route frontend changes only; do not rerun DB suite. Current frontend final run and browser acceptance pending. Use `M01_M05_BROWSER_ACCEPTANCE.md` for one combined workflow; older 97/99 pending and multi-document startup steps are superseded.

## Final automated frontend acceptance update

Owner 72/72 Vitest tests across 20/20 files passed in 14.79s; TypeScript, ESLint zero warnings and production build (2.40s) passed. Main 565.48 → 285.14 KB (49.57% reduction), gzip 170.90 → 89.67 KB (47.53% reduction), route chunks generated and oversized warning gone; non-blocking jsdom canvas diagnostic remains. Database 99/99 twice remains accepted. Automated verification complete; actual real-account browser evidence pending. Do not rerun tests or change code before browser acceptance: use [M01_M05_BROWSER_ACCEPTANCE.md](M01_M05_BROWSER_ACCEPTANCE.md) for single guarded startup and checklist.

## M03 observation map correction — 28 December 2026 IST

Owner browser evidence: all five M01–M05 intelligence modules returned expected reference predictions; M03 classification, Grad-CAM and save confirmation, field creation and consolidated prediction history verified. Map opened with OpenStreetMap tiles, no visible observation marker and default India-wide viewport. The exact saved record's coordinates were not supplied, so do not infer that the owner actually opted into a geotag. Source-confirmed map defect: the previous `FitBounds` helper was never mounted; React Leaflet initial center is not reactive and existing farm/point controller ran only with a selected field/draft position. Saved observations arriving after mount or with global/no-field view could remain off-screen. Existing code also used Leaflet Default auto image-path discovery for Vite asset URLs and displayed a coincident form marker over a saved marker. Existing verified DB tests and source show explicit form latitude/longitude validated as a finite pair; gateway converts to `(lon,lat)` only for PostGIS containment; JSON snapshot stores numeric named latitude/longitude; list/get owner-scoped, optional field and module filters; no persistence/backend change.

Fixed M03-only viewport behavior via opt-in `observationViewport` on shared map. One saved marker centers at zoom 15, multiple fit bounded zoom, async arrival and filter changes reframe; explicit icon URLs instead of Leaflet Default auto-path for observation pins. Markers from saved M03 history only, reject missing/non-numeric/non-finite/out-of-range coordinates and nonmatching field IDs; preserve actual zero coordinates; popup shows crop/disease, uncalibrated confidence and saved timestamp. Map is intentionally scoped to current history page (visible page/filter label); no speculative global fetch or location synthesis. Untagged predictions show explicit empty/location guidance, no substitute pin or invented center. Neutral world viewport only if user deliberately enables picking without data; not saved or marked. Form marker is distinct and suppressed if coincident with saved pin. Field selection clears old form coordinates. Attribution/privacy retained. No qualified artifacts, backend contract, other module behavior or DB changes.

Targeted Vitest: **17/17 passed across 3/3 files in 4.89s** (`DiseaseDetection.test.tsx`, `MapContainer.test.tsx`, `diseaseService.test.ts`); TypeScript no-emit and scoped ESLint zero warnings passed. Tests verify transport ordering/omission, valid markers including zero, field filtering, delayed responses, empty state, map click/refresh and no draft overlap, actual map controller setView/fitBounds, marker icon/popup props and attribution. Leaflet rendering mocked for focused checks, actual browser marker visibility remains owner retest, full prior DB/frontend runs historical for their baseline. No rerun of DB/inference/model training or whole-project audit.

### Owner retest (existing guarded acceptance session)

1. Keep existing loopback backend/M03 and disposable PostgreSQL running; if services were stopped, use guarded startup in `M01_M05_BROWSER_ACCEPTANCE.md`. Vite normally hot-reloads changed frontend; hard-refresh `http://127.0.0.1:5173/disease-detection` as farmer A. No credential reset, database migration, fixture recreation (if already running), or full test rerun.
2. Select your own previously created active polygon field. Confirm existing geometry; use e.g. 18.5205 latitude and 73.8505 longitude ONLY if still inside the actual acceptance polygon. Enable Save an observation location, enter both numbers or select a point on the map. Upload the same SHA-verified frozen validation photo. Analyze leaf. Observe `X-Prediction-History-Status: saved` and record ID; in DevTools inspect the actual multipart named fields and matching `GET /api/v1/predictions?module_id=M03&field_id=...` record input_snapshot for numeric latitude and longitude. Do not copy authorization headers/cookies. If the older saved row has null location, that row correctly has no marker; do not edit it or fabricate a coordinate.
3. Open observation map (or keep it open during submit), confirm it centers on the saved observation; click marker for crop/disease, actual confidence and observation saved date. Network marker/icon resource only if needed, verify OpenStreetMap attribution and privacy notice. Submit another explicit point inside same polygon and verify both markers, fit bounds, no duplicate draft pin at same location. Reload using the field link, reselect field if needed; verify saved marker(s) remain. With No field selected the history scope is all owned field-linked and unassigned predictions; field selection must exclude other-field/unassigned markers. Current history page scope is displayed; page navigation should reframe around its saved observations.
4. Use a separate owned field/no-geotag history and submit a normal untagged prediction with location checkbox off; saved history must show explicit map exclusion, no fabricated pin. For a field without geotagged observations confirm the empty state; for map picking alone neutral/field view is clearly not a saved marker. Verify B cannot read A's field/observations (403/404 per contract); no additional DB mutations beyond tagged browser tests.
5. Return actual map result, marker popup and actual matching snapshot coordinate evidence, without private secrets. Keep browser acceptance open until verified. Historical M01–M05 successful predictions recorded as owner evidence; no fabricated HTTP status/log correlation or unreported granular assertions.
