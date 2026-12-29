# Integrated private local release candidate — 29 December 2026 IST

Status: preparation and source reconciliation verified; owner approval required before development database writes. No deployment, Git commit/push, model training, held-out evaluation, destructive database operation, or disposable database transfer.

## Read-only development inventory

Actual configured target from the ignored backend configuration, independently checked using a read-only transaction: `127.0.0.1:5432/krishinect`, `postgres`, PostgreSQL 18.4, PostGIS 3.6.2. Actual revision `012_mandi_commodity_scope`; repository single head `014_google_oidc`. Verified linear path 012 → 013 (knowledge category/verification metadata) → 014 (nullable password for Google-only identities, identity/flow/onboarding tables). No schema mutations performed. The development database is separate from the disposable database on 55433.

Existing record counts: 37 users (28 Farmer, 9 Buyer), 28 farmer profiles, 9 buyer profiles, 11 crop listings, 6 messages, 271 crop categories, 1,732 mandi markets, 16,205 mandi observations, 3 mandi import runs, 11 auth rate-limit buckets; 0 session/refresh/action tokens, farms, fields, knowledge documents/chunks, prediction records, enquiries, notifications and other inspected app-domain records. No known `pc-*@example.com` or `qa-*@example.com` user pattern matched; this is not a determination of the legitimacy of every existing account. Preserve all existing records.

Mandi reconciliation used the existing approved CSV and sourced coordinate crosswalk, not a new download: normalized SHA-256 `b05d6f60e0e8013f6d9152327c8353c9a1811651cdceb68a97f2706fec8dcf4c`; 16,200/16,200 exact identity/price matches (date 28 Dec 2026), 0 missing, 0 extra official identities, 0 conflicts, 0 duplicate keys; three of three pilot coordinates/provenance matched. The five legacy non-official observations are preserved, not published as official data. 265 mandi-only categories already present. **Do not import mandi again.**

Knowledge manifest validated: `backend/knowledge/starter_corpus.json`, 15 approved unique records, SHA-256 `fe93fdf36f399fcab3a90b77ae584cdceee3681e511b3dd04e92bf4507918681`. All 15 keys missing, no conflicts or other documents. After approved migration, ingest only absent manifest resources through the existing ingester; no synthetic data, copied users or tokens. Source provenance/licence conditions unchanged.

## Backup completed before changes

Private local directory outside the repository:

```text
D:\workspace\krishinect-local-release-private\development-20261229T084143234681Z
krishinect.dump (1,186,033 bytes)
BACKUP_MANIFEST.json
```

- Archive SHA-256: `df0dfcd239aa8900ca2bdac9001e166e7eb304695f9a4cea8b363dc653d7f291`.
- Manifest SHA-256: `c0e19d98cb90ff03b7615183c2c7a3002e072fb363989b5ae70ea90b4fc6f358`.
- PostgreSQL 18 custom-format `pg_dump`, read-only connection options. `pg_restore --list` and full payload reading into the null device succeeded without connecting to any database. Before/after read-only inventory and per-table aggregate row fingerprints matched. Idle pgAdmin 4 connection observed, no active other development clients at backup. No actual restore rehearsal; keep this sensitive archive private, never commit/upload it.

## Step 1 — owner review and explicit permission

Stop the old disposable backend/frontend from their own terminals, and disconnect the development database in pgAdmin (do not stop PostgreSQL). Ensure no other development clients/writers remain; do not forcibly terminate unrelated processes. Review the preceding identity, backup and migration plan. PostgreSQL on 5432 is already running; no service restart or provision required. If stopped later, start only its existing verified Windows PostgreSQL instance through normal authorized administration, then run inspect again.

```powershell
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform'
$py = Join-Path $PWD '.venv\Scripts\python.exe'
$backup = 'D:\workspace\krishinect-local-release-private\development-20261229T084143234681Z'
$manifestHash = 'c0e19d98cb90ff03b7615183c2c7a3002e072fb363989b5ae70ea90b4fc6f358'
& $py -B .\scripts\local_release_db.py inspect
if ($LASTEXITCODE -ne 0) { throw 'Read-only reconciliation failed; stop' }
& $py -B .\scripts\local_release_db.py apply --backup-dir $backup --manifest-sha256 $manifestHash
if ($LASTEXITCODE -ne 0) { throw 'Migration/catalogue approval or verification failed; stop' }
```

Only type `APPLY-KRISHINECT-DEVELOPMENT-014` if explicitly approving the additive migrations and missing catalogue ingestion. The script rechecks the exact development identity, head, migration file checksums, archive+manifest hashes, full row fingerprints, no other development connections and source reconciliation before writing. The synthetic/disposable target, all test mutation opt-ins and provider calls are excluded. It compares existing counts and unchanged-schema row fingerprints after migration, then adds only missing approved catalogue resources, verifies all 15 and checks unrelated records unchanged. No mandi import, sample seeding, account creation, reset, truncate, downgrade or automatic restore. If state changed since backup, inspect and create a new backup with `local_release_db.py backup`, review its new manifest hash and directory before approval. If any stage fails, preserve the backup and inspect; do not rerun blindly or automatically restore. Migration operation is prepared, **not executed**.

## Step 2 — one unified private startup

The existing verified PostgreSQL instance stays external to the runner. Owner-side execution must be authorized for legitimate local processes and exclusively the approved provider requests. The managed six-service readiness execution was rejected for unsolicited Visual Studio telemetry after two services passed; no alternate run to circumvent that rejection. Obtain authorized execution clearance for the legitimate startup, not blanket authorization for unrelated telemetry. Do not retry if the environment blocks it again.

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform'
& .\.venv\Scripts\python.exe -B .\scripts\start_local_release_candidate.py
```

The script rejects occupied app ports (do not blindly kill listeners), checks current dev head and approved catalogue/mandi, asks for explicit `NONCOMMERCIAL-PRIVATE-LOCAL` consent for approved private research and noncommercial weather use, prompts privately for STARTTLS SMTP host/port/sender/app password and Google web-client ID/secret. The local OAuth callback remains exactly `http://127.0.0.1:5173/api/v1/auth/google/callback`. It retains the existing dev JWT secret and uploads directory; no secrets in command arguments, files, or frontend environment. No fake email configuration. It verifies effective backend configuration without contacting providers, starts only loopback services with isolated process environments, no model training or arbitrary override artifacts, and checks the Vite same-origin proxy and backend readiness. No callback query/access logging. Ctrl+C stops only its own app child groups; PostgreSQL remains running. No automatic rollback/restoration.

| Port | Service | Expected health |
|---|---|---|
| 5432 | Existing PostgreSQL / PostGIS | Verified identity and 014 head |
| 8001 | M01 | /health/ready 200 ready |
| 8002 | M02 | /health 200 healthy, model_loaded=true |
| 8003 | M03 | /health/ready 200 ready |
| 8004 | M04 | /health/ready 200 ready |
| 8005 | M05 | /health/ready 200 ready |
| 8006 | M06 private historical research | /metadata history available, 50 series, zero supported forecasts; /health/ready 503 expected |
| 8000 | FastAPI | /ready 200; Google status enabled |
| 5173 | React/Vite | Same-origin /api/v1/auth/google/status 200 enabled |

M06 forecast pins excluded from child environment; no forecast result promoted. Restricted research artifacts local private only, no public/hosted release or source redistribution before rights approval.

Actual execution evidence before migration: pre-existing backend /health and /ready HTTP 200, frontend proxy /api/v1/auth/google/status HTTP 200 enabled=false; these belonged to the already-running environment, not proof of final integrated development startup. All runtime paths and three externally pinned artifact checks passed. Managed models-only run started M01 and M02 and verified their exact readiness contracts HTTP 200; rejected during subsequent local model startup by managed security review due to unsolicited Visual Studio telemetry. M03-M06 combined readiness and integrated startup remain unverified; no retry or workaround. Known M01/M02 process IDs no longer present when checked after rejection. Python AST checks passed; invalid reviewed-manifest hash was rejected before writes. Full current lint/build/broad regression deferred to consolidated acceptance.

## Step 3 — one integrated browser acceptance session

Open `http://127.0.0.1:5173` only. Use legitimate existing development accounts or explicitly owner-created real test accounts; do not import disposable accounts, create scripted synthetic fixtures or use production credentials. Fresh sign-in if previous disposable-session cookies exist. Record evidence against FINAL_CONSOLIDATED_ACCEPTANCE_PLAN.md. Reuse accepted core local functionality; focus on integration:

1. Verified Farmer and Buyer sign-in, Google callback/onboarding/linking and session persistence/role isolation; remaining recovery and duplicate-registration checks. Existing accounts are not overwritten, no admin promotion unless specifically approved.
2. Existing dashboard/marketplace/listings/messages and expected preserved account-owned data; field/GIS workflow using owner-approved development test field; field records and history. Check ownership/authorization and mobile/keyboard navigation. Do not use real private farm coordinates for an external provider without permission.
3. M01–M05 service-to-gateway UI and history persistence using existing reference inputs in M01_M05_BROWSER_ACCEPTANCE.md; no repeat held-out evaluation. M06 historical graph, dates and series identities, explicit predictive unavailability.
4. Operational mandi: existing 16,200 official observations/271 categories, filters/pagination/nearby pilot, no repeat import. Knowledge: 15 approved resources, links/retrieval and insufficient-evidence behavior, no synthetic content. Weather: existing approved provider, field accuracy/switching, ownership, refresh, stale/unavailable; explicit Celsius and clean attribution.
5. B01 final Living Terrain rendered review across existing mobile/desktop pages, including authentication, weather, GIS/map, knowledge, mandi, intelligence, market and field records. Check contrast, independent sidebar scroll, responsive form/table alignment, focus and keyboard actions, error/empty states. Previously corrected source changes preserved; no unnecessary extra feature implementation. Capture exact genuine defects only. Run deferred full regression/build once on frozen candidate in authorized environment; integration tests only on disposable target.

## Owner execution evidence — 29 December 2026 IST

Owner-side development reconciliation passed (012 to 014 plan; 37 users, 16,200 exact official mandi observations, zero missing/extra/conflicting/duplicate official identities, 3/3 pilot coordinates; 15 missing approved catalogue keys). Initial apply stopped safely on another development client. After disconnection, the owner reported `Development migration and missing approved catalogue complete; no mandi reimport or fixture transfer.` This supersedes the pending migration statements above.

First unified startup verified M01–M05 HTTP 200 but stopped cleanly on missing `uvicorn` in the M06 dedicated environment. On the subsequent owner-side startup, M01 `/health/ready`, M02 `/health`, M03–M05 `/health/ready`, M06 `/metadata`, backend `/ready`, backend Google status and Vite-proxied Google status all returned HTTP 200. M06 reported 50 private historical series and expected forecast readiness HTTP 503. The runner reported `Unified candidate ready` at `http://127.0.0.1:5173`. Backend provider configuration validation passed without external provider requests. M03 emitted a non-blocking TorchScript deprecation warning. This is actual owner-side integrated startup evidence, not a new managed-session test or browser/provider acceptance result. Automatic mandi sync remains disabled.

Remaining gates: integrated browser acceptance, B01 rendered visual review, consolidated automated gates and production readiness/rights/provider configuration. No public launch or Git writes.

## 29 December 2026 IST — integrated browser acceptance (owner attestation)

Owner confirmed that the Farmer and Buyer workflows were tested and subsequently confirmed completion of Administrator testing ("every testing done"). Record role-level integrated browser acceptance as owner-confirmed on the normal development candidate, following successful guarded migration/catalogue activation and eight-process startup. The owner did not supply a new case-by-case C02 matrix, exact HTTP traces or each viewport/accessibility result; do not fabricate those or count this as new automated verification. Previously documented individual successes remain valid. No new defect was reported at this checkpoint. M06 remains private historical-only (forecast unavailable); automatic mandi synchronization remains disabled with manual CSV fallback. The remaining release gate is frozen-candidate automated evidence, scoped Git review, production rights/configuration/security/rollback and explicit deployment approval. No commit, push or public deployment authorized by this attestation.

29 December 2026 IST - Approved development data publication completed (owner execution plus independent managed read-only readback). Backup `development-20261229T172847766967Z` (1,213,230 bytes), archive SHA-256 `015130c4b1f01f50e32de95e6bae5cd15ce80fff6a36e7fb1913049490c1b96b`, manifest SHA-256 `1a2e6dc2b4e520da468de54fa9bd096076a7f36f3454a9e466cde653a75c7170`. Private evidence `approved-catalogue-publication-v1.json`, SHA-256 `1344c6331f224e4ba70e388b622a5e2b62acaea97eb37958b4dc29fd45ea353d`, PASS. Retained snapshot import `f16eeea6-d2f5-42d1-8486-a2d64f8afda7`: 14,141 inserted, 0 updated/unchanged/rejected, exact subsequent read-only parity 14,141, existing rows preserved, no provider calls or fake live-sync events. Development identity independently read back: `krishinect` / `postgres`, loopback port 5432, PostgreSQL 18.4/PostGIS 3.6.2, read-only transaction, revision `014_google_oidc`. 30,341 official prices (16,200 Dec 28 + 14,141 Dec 29), five preserved legacy observations, 30,346 total, no duplicate keys; 283 categories including 277 mandi-only; 39 existing users; 35 approved knowledge documents and 55 chunks (20 new single-passage resources), original documents untouched. Service-level read-only source status: official AGMARKNET/data.gov.in attribution via India API; latest observation Dec 29, last successful import 29 Dec 23:00:12 IST, is_stale=false, 0 rejected. Both OGD and India API development synchronization disabled/not_run; this is correct for a retained snapshot transfer, not a live attempt. Disposable live acceptance and official cooldown remain separate. Narrow owner visual confirmation of new counts/freshness and Knowledge Hub may accompany final release checks; no other browser or automated rerun required absent changes. Repository baseline still main `776e68f`; exactly 357 changed/untracked paths match seven proposed groups, index empty, tracked diff whitespace check clean (CRLF conversion notices only). No commits, push or deployment performed; no GitHub workflow directory exists yet. Next: owner-approved scoped commits after source-rights exclusions and staged review, then CI/CD and private production preparation. Public artifact redistribution/hosting rights remain independent mandatory gates; preserve M06 historical-only restrictions.
