# Post-Claude owner browser acceptance

**Status: functional owner smoke confirmed; detailed assertion acceptance remains pending (section 4).** Baseline `741f2b5` plus stabilization working tree. Owner already passed two warning-strict 95-case integration runs; do not rerun them for this checklist. Use only isolated `127.0.0.1:55433/krishinect_test_disposable`, role `krishinect_test`, PostgreSQL 18.4 / PostGIS 3.6.2. No development/production data, migrations, database restarts, model changes or cleanup.

## 1. Guarded startup (four fresh PowerShell terminals)

Stop only the previously owner-started frontend/backend/model processes in their original terminals using Ctrl+C. Leave PostgreSQL running. Check that the following command returns no listeners before starting; investigate any output, never kill unidentified processes.

```powershell
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
    Where-Object LocalPort -in @(8000,8001,8002,5173) |
    Select-Object LocalAddress,LocalPort,OwningProcess
```

Terminal 1 — M01 (existing artifact, read-only checksum):

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform\ml-services\crop-recommendation'
$env:PYTHONPATH = Join-Path $PWD 'src'
$env:CROP_MODEL_ARTIFACT_DIR = Join-Path $PWD 'artifacts/crop-recommendation'
if ((Get-FileHash -LiteralPath (Join-Path $env:CROP_MODEL_ARTIFACT_DIR 'model.joblib') -Algorithm SHA256).Hash -ne 'CA088012F1A7D7CA19C1C4D4066CA100E6D6004C8296AEef4F30B3B46184311E') { throw 'M01 artifact mismatch' }
try { ..\..\.venv\Scripts\python.exe -m uvicorn crop_recommendation.api.app:app --host 127.0.0.1 --port 8001 } finally { Remove-Item Env:PYTHONPATH,Env:CROP_MODEL_ARTIFACT_DIR -ErrorAction SilentlyContinue }
```

Terminal 2 — M02:

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform\ml-services\fertilizer-recommendation'
if ((Get-FileHash -LiteralPath 'artifacts/final_model/fertilizer_recommendation_pipeline.joblib' -Algorithm SHA256).Hash -ne 'D4B13B0453A3949415948671CEA4E7D888A4FB8B47D8311A39F120C7DB542850') { throw 'M02 artifact mismatch' }
..\..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8002
```

Terminal 3 — inspect successful model readiness first, then start verified backend:

```powershell
$ErrorActionPreference = 'Stop'
if ((Invoke-RestMethod 'http://127.0.0.1:8001/health/ready').status -ne 'ready') { throw 'M01 not ready' }
$m02 = Invoke-RestMethod 'http://127.0.0.1:8002/health'
if ($m02.status -ne 'healthy' -or -not $m02.model_loaded) { throw 'M02 not ready' }
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform'
& .\scripts\start_post_claude_browser.ps1 -CreateAcceptanceFixtures
```

Enter the dedicated database password and four distinct temporary account passwords privately. The script checks parsed and actual target read-only, versions, existing migration `011_governance_knowledge`, repository mutation gates and effective application configuration before fixture writes. It creates two new farmers (A/B), a buyer and a verified account promoted through the existing operator admin service; no previous account is changed. It imports five clearly synthetic mandi rows (two same-name markets with distinct identities plus a stale market) and one cited synthetic knowledge document under a unique tag. Record generated emails/tag privately; no passwords, tokens, cookies, or DB URLs in evidence. Test-mode memory email is not external delivery. No external weather request. Old owner records remain untouched; uploads go into a new temporary folder, so previously uploaded media need not resolve here. New fixtures and uploads are retained deliberately. Fixture bootstrap failure may leave newly created tagged records; stop and report, do not clean up globally. The script clears bootstrap passwords and mutation flags before serving, and process-local DB credentials on exit. No actual script execution by the managed agent is claimed.

Terminal 4 — readiness and frontend:

```powershell
$ErrorActionPreference = 'Stop'
Invoke-RestMethod 'http://127.0.0.1:8000/health'
if ((Invoke-RestMethod 'http://127.0.0.1:8000/ready').status -ne 'ready') { throw 'Backend not ready' }
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform\frontend'
$env:VITE_API_URL = 'http://127.0.0.1:8000'
try { npm run dev -- --host 127.0.0.1 --port 5173 --strictPort } finally { Remove-Item Env:VITE_API_URL -ErrorAction SilentlyContinue }
```

Use only `http://127.0.0.1:5173` (not localhost). Direct loopback API origin allows image URLs and exercises credentialed CORS. Use separate browser profiles for each role plus a signed-out visitor; private windows within one profile can share cookies. Keep StrictMode enabled. Browser DevTools Network: record method, route, status, selected non-secret response headers, not request cookies or JWTs. Use the new fixture tag in every name/search; do not assume globally empty catalogue.

## 2. Prioritized acceptance checklist

| ID | Owner action | Pass evidence |
|---|---|---|
| PC01 Session / roles | Log in A, B, buyer and admin in independent profiles; reload dashboards and a deep link. Logout buyer, confirm protected-page redirect, log back in. | Correct roles, refresh and `/users/me` succeed after reload; refresh HttpOnly, no persistent token in storage; no repeated 401 loop; logout and fresh login work. Admin nav only admin; buyer/visitor cannot access farmer routes; farmer/buyer cannot enter `/admin`. |
| PC02 GIS area / grouping | A creates a farm in `/farms`; create a field polygon in `/maps` using coordinate entry; enter (lat, lon) 18.5200,73.8500; 18.5200,73.8510; 18.5210,73.8510; 18.5210,73.8500. Open its records, select the new farm in the Farm dropdown and Save details. | Approx. 1.17 ha for polygon; compare map, field detail and `/analytics` (use fresh A, before adding other fields); same hectares within display rounding. Point field with manual 0.5 ha remains distinct. Reorder polygon into bow-tie (1,3,2,4) in a new field and verify rejection, no invalid persisted geometry. Export/import only test-created GeoJSON; verify expected geometry and names. |
| PC03 Revisions / stale edit | A opens same polygon editor in two tabs of the same profile after login; capture both edit snapshots before saving. In tab 1 move a vertex and save; in tab 2 make different geometry edit and save without refreshing. | First PATCH succeeds; second stale PATCH returns 409 and shows conflict; fresh reload retains first edit, revision increases only for valid change. If two-tab refresh itself revokes session, record that separately rather than changing cookie protections. |
| PC04 Field records / ownership | A opens field details, creates crop cycle, soil observation and activity; view timeline, correction/void per available controls, archive field then restore through available field controls. B attempts A's copied field URL; buyer attempts same route. | A records persist; archived field and history not destroyed; ownership denial (403/404) or guarded route for others; no private geometry/history leakage. No new prediction attached to archived field. |
| PC05 Real model history | A opens `/crop-recommendation` and `/fertilizer-recommendation`, selects active field and valid cycle if offered, enters inputs below; inspect result and field detail/timeline after reload. | Both real model labels/confidence/version rendered, gateway 200, `X-Prediction-History-Status: saved` and record ID; field/cycle association persists; no fabricated record. Correlate upstream 200 with timestamps only if observed. Run without selected field separately; verify no field association. |
| PC06 Prediction failure / isolation | With A, use a second new field, start real prediction while archiving that field from an already open tab if feasible. Separately stop only own M01 process briefly, request M01, then restart via Terminal 1. Use buyer and anonymous API probes in [R01_BROWSER_ACCEPTANCE.md](R01_BROWSER_ACCEPTANCE.md) section 4 (the Vite `/api` proxy remains available for those probes; network statuses only). | If inference wins but write fails, explicit failed/unknown save notice and no false saved record; if race not observed, mark persistence-failure UI control covered by automated tests only, not manually reproduced. Unavailable model shows real error/no fabricated result. Buyer 403, anonymous 401 and no upstream call if log evidence available. Never manually break DB or fabricate response to force this condition. |
| PC07 Marketplace unit / visitor | A creates tagged Wheat draft then publishes listing with image, kg price/quantity and optional coarse public location; create distinct tagged Wheat quintal listing. Visitor searches tag and opens detail before and after activation; try numeric bounds and sort with/without unit. | Draft hidden, active listing visible anonymous; no exact private field location/contact leak; image works for new upload. kg and quintal never numerically compared; numeric filters/sort require explicit unit, expected tagged rows only. Visitor redirected to login for protected actions. Analytics separated by unit; mixed aggregate not misrepresented. |
| PC08 Inquiry / messaging / lifecycle | Buyer discovers via radius around published location, favorites/unfavorites, sends inquiry; A responds; buyer and A exchange messages and see notifications, reload both. B attempts inquiry URL/other user's private records. A archives one tagged active listing and attempts sold workflow on another. | Radius uses approximate public point and excludes locationless rows when radius set; inquiry history stays participant scoped; favorites, messages, notifications persist. Archive removes public listing while retaining owner history; archived repeat operation and sold terminal enforcement verified by integration suite; no hard deletion. Visitor/buyer cannot edit other listing; B cannot see private inquiry. Only edit tagged records. |
| PC09 Mandi provenance / series | A opens `/mandi`, filters Maharashtra, district `QA <tag>`, Wheat. Inspect cards, row provenance and 30-day trend; nearby search around 18.52,73.85 as available. | Two same-name `Twin` markets remain separate; trend uses one series, not mixed 1000/1100 with 3000/3100; distinct stale row 5000 flagged; source `qa-browser-<tag>` and import presence, dates, units, variety shown. Nearby identities/distances sensible. Legacy unverified rows, if present, explicitly marked; production exclusion already proven by strict DB regression, not by running production mode against this fixture DB. |
| PC10 Governance | Buyer uses report action where available on tagged active listing. Admin opens `/admin`, finds tag, hides that listing, resolves/dismisses report as appropriate; confirm visitor cannot discover it, then restore. Suspend B only after its other checks, confirm its session denied, reactivate and fresh login. Inspect audit entries. | Actual moderation affects public catalogue, preserves owner records and audit trail; unauthorized roles denied; only tagged account/listing affected; no other owner data changed. Last-admin safety covered automated, do not attempt locking yourself out. |
| PC11 Knowledge / weather / analytics | A searches `/knowledge` for `krishinectfixture<tag>` then a unique nonexistent term; `/weather` for tagged field; `/analytics` and both dashboards after reload. | Cited synthetic text/source, no invented advice for no match; disabled weather shows honest unavailable state, no fake forecast; counts and units based on actual records. Approved live provider/corpus acceptance remains separate. |
| PC12 UX smoke | Review all above pages at desktop, mobile 390px, short height and 200% zoom; tab navigation, drawer/sidebar, map controls, loading/empty/error and success; check M01/M02 heading contrast. | No blocking inaccessible controls/overflow or role leakage; record UI-01/02/03 and any remaining design backlog, not full accessibility certification or premium redesign acceptance. |

M01 input: N=90, P=42, K=43, temperature=25.6, humidity=82, pH=6.5, rainfall=203. M02 input: Satara, Dark Brown, Wheat, N=100, P=45, K=45, pH=6.5, rainfall=500, temperature=15. Record actual predictions, confidence and versions, not the historical R01 output as today's evidence.

## 3. Completion evidence and shutdown

Return PC01-PC12 individually as PASS / FAIL / BLOCKED / AUTOMATED ONLY with short actual observations, relevant HTTP status, fixture tag, and actual model outputs and upstream log correlation if observed. Include any new UX or privacy issues. Redact secrets, cookies, raw authorization headers and private account identifiers. Do not claim third-party weather, production data licensing, ML modules M03-M06, full redesign or deployment accepted.

After logging out test accounts, stop only four owner-started foreground processes with Ctrl+C in their terminals; leave PostgreSQL running. In backend terminal, verify no process-local credential/gate variables remain without printing values:

```powershell
@('DATABASE_URL','TEST_DATABASE_URL','JWT_SECRET_KEY','KRISHINECT_ALLOW_TEST_DB_MUTATION','KRISHINECT_TEST_DB_DISPOSABLE','PC_FARMER_A_PASSWORD','PC_FARMER_B_PASSWORD','PC_BUYER_PASSWORD','PC_ADMIN_PASSWORD') | ForEach-Object { if (Test-Path -LiteralPath "Env:$_") { throw "Unexpected remaining process variable: $_" } }
```

Owner smoke evidence is now recorded in section 4. The reviewed stabilization commits may proceed on that qualified checkpoint; outstanding assertions remain explicitly open. No agent push, ML file staging or unrelated remediation.

## 4. Owner-reported smoke evidence and checkpoint closure - 27 December 2026 IST

The owner confirmed successful authentication, session persistence, farm and field management, field history, M01/M02 predictions, marketplace and messaging workflows. Service-unavailable handling was observed. Knowledge search showed the appropriate insufficient-evidence state. These are owner-reported functional smoke observations, not independent execution by the managed agent and not a PC01-PC12 assertion-by-assertion report. No new model outputs, network captures, service-log correlation, specific account/fixture details or responsive/accessibility measurements were supplied.

| Case | Evidence disposition | Outstanding specific assertions |
|---|---|---|
| PC01 | Authentication/session-persistence smoke confirmed | Individual role/account reloads, cookie flags, logout/fresh login, revoked/expired sessions, cross-tab behavior and access-denial statuses not separately reported |
| PC02 | Farm/field management smoke confirmed | Exact polygon area across surfaces, grouping, invalid topology, point area and import/export not separately reported |
| PC03 | No specific browser evidence; automated revision regression passed | Actual stale-editor PATCH 409 and persisted winning revision |
| PC04 | Field history smoke confirmed | Individual crop/soil/activity operations, corrections, archives/restore, cross-owner and buyer denial |
| PC05 | M01/M02 prediction smoke confirmed | Actual labels/confidences/versions, field/cycle linkage, saved record IDs/headers, timeline reload and correlated upstream HTTP 200 not supplied |
| PC06 | Service-unavailable handling observed | Which service/status, distinct history-write failure, buyer/anonymous model calls and absent upstream traffic not separately reported |
| PC07 | Marketplace smoke confirmed | Public visitor browsing, image/coarse-location privacy, draft/active visibility and same-unit comparisons not individually attested |
| PC08 | Marketplace and messaging smoke confirmed | Inquiry/favorite/notification lifecycle, radius order, archival/terminal sold behavior, participant privacy and persistence not individually attested |
| PC09 | No specific browser evidence; automated mandi regressions passed | Rendered source/series/freshness and nearby identity; real approved data ingestion still pending |
| PC10 | No specific browser evidence; automated governance regressions passed | Separate administrator moderation, report resolution, suspend/reactivate, denial and audit browser checks |
| PC11 | Knowledge insufficient-evidence state confirmed | Approved cited corpus, live weather, analytics totals and unit breakdown not individually attested |
| PC12 | No specific responsive/accessibility or visual measurements | Comprehensive redesign, mobile/keyboard/zoom/contrast/sidebar checks and accessibility acceptance pending |

Checkpoint closed at functional smoke + automated regression level, with the above assertions retained for future focused acceptance. No row is marked fully PASS without explicit evidence. The actual use of the guarded bootstrap, synthetic fixture persistence and startup/shutdown commands was not separately reported. Prior R01 browser evidence remains historical and is not substituted for current results. Live weather configuration, real mandi ingestion and approved agricultural knowledge corpus remain unverified; M03-M06 platform integration remains pending. The earlier runbook is retained for later focused checks, not a requirement to repeat already successful suites. No DB/test/model execution or source changes in this closure.

## Current overnight acceptance sequence

The earlier 95-case baseline evidence is historical. The current 99-case suite (two new regional intelligence cases after M03) is collected but not executed here. Run guarded DB verification twice before browser checks; `OVERNIGHT_EXECUTION_REPORT.md` supersedes the older scope with five loopback ML services, precise D/Y/I checks and pending owner evidence. Do not declare individual PC checks passed based on historical broad smoke. External weather remains disabled in guarded startup; real mandi and approved corpus are separate tasks.

## Owner database acceptance and frontend status update

Owner confirmed both current 99-case warning-strict database runs passed (161.24s / 171.43s), no failure/error/skip; isolated identity and gates passed, credentials cleared. Four prior integration failures resolved. Current frontend final corrective pass and real-account browser acceptance remain pending; use [M01_M05_BROWSER_ACCEPTANCE.md](M01_M05_BROWSER_ACCEPTANCE.md) as the consolidated startup and acceptance workflow, rather than duplicating earlier PC/D/Y/I procedures. No need to repeat database verification for frontend-only changes.

## Final automated frontend acceptance update

Owner 72/72 Vitest tests across 20/20 files passed in 14.79s; TypeScript, ESLint zero warnings and production build (2.40s) passed. Main 565.48 → 285.14 KB (49.57% reduction), gzip 170.90 → 89.67 KB (47.53% reduction), route chunks generated and oversized warning gone; non-blocking jsdom canvas diagnostic remains. Database 99/99 twice remains accepted. Automated verification complete; actual real-account browser evidence pending. Do not rerun tests or change code before browser acceptance: use [M01_M05_BROWSER_ACCEPTANCE.md](M01_M05_BROWSER_ACCEPTANCE.md) for single guarded startup and checklist.
