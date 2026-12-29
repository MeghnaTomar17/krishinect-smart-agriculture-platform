# M06 accelerated checkpoint — 28 December 2026 IST

Baseline main `776e68f`; preexisting uncommitted platform/ML changes preserved. No Git write, database access, model fitting or final holdout inference. No 2025 original download attempted through a workaround.

| Area | Actual result |
|---|---|
| Dataset | Streaming re-audit 20,829,034 rows, 5 pinned sizes/hashes and schemas matched, 2026-04-21 cutoff. Bounded cohort 84,311 rows, 702 series, zero exact duplicate excess/conflicting groups; full-national duplicate scan not run. |
| Source / units | Original compiler's 2022–24 metadata and row parity support bounded private INR/quintal research only; direct government dated record parity/public rights unresolved. Original 2025 missing. |
| Approved mapping / splits | 50 V1 series; reconstructed train/validation membership and features pass. 2025 provisional 788/740/693 never evaluated. |
| V1 | Prior selection verified: persistence, persistence, Random Forest; MAE 80.378824/93.162819/104.208757, MASE 1.252348/1.465036/1.710219. No trained-score recomputation beyond prior stored evidence. |
| V2 | Existing protocol/candidates/folds and notebook preserved. Real expansive preprocessing rejected by managed reviewer. No generated expanded manifest/package or training. |
| Final evaluation | One-shot evaluator implemented, verifies source/selection/holdout/dependencies; metrics/gates, per-series and predictions reports, forward historical snapshot export. Synthetic tests only; no final score or real forecast export. |
| Service | Private historical mode 50 series/6,563 valid weekly values, 2024-12-29 cutoff. Actual HTTP service verifies separate liveness, readiness 503, discovery, history, forecast 503, invalid horizon/unknown series 422. No present-day forecast. |
| Integration | Farmer-only gateway with bounded HTTP, role checks, schema, ID/horizon match, unavailable mapping; lazy frontend with distinct history/forecast states, chart/records, exact selectors, navigation/dashboard and startup config. No DB change. |
| Automated | 32 M06 tests passed (1 Starlette testclient deprecation warning), 23 gateway security tests passed warning-strict, 6 frontend targeted tests passed (3 M06, 3 existing route tests); TypeScript and scoped ESLint passed. Actual local HTTP checks passed, browser end-to-end pending consolidated acceptance. |
| Completion | M06 standalone functional shell and history verified, final forecasting qualification/deployment blocked. G3/R04 remain open. |

## Exact source discrepancy and access boundary

Mirror `data/raw/hf-62ad5b4/mandi_daily_2025.parquet`: 71,858,358 bytes, SHA-256 `65a848dfc4be3f84a911e5375abfa5d67481cf547c6a9ae382932d9166bb5e93`, verified. Original Kaggle v134 file `parquet/2025.parquet`: 65,758,648 bytes, local `data/raw/source-review-20261227/kaggle_v134_2025.download` absent. Originals 2022–24 present; neither source-review directory nor Downloads inventory contained the expected original size/name. Kaggle slug `khandelwalmanas/daily-commodity-prices-india`, ID 8543411, version 134 dated 2026-04-23. Original publisher inventory lacks a content SHA; never substitute the mirror digest. Local Kaggle env credential indicators and standard credential files absent; CLI not on PATH. No credentials read. Public page located but not readable in web tool. Managed original acquisition was previously rejected due to unrelated Visual Studio telemetry request of unknown payload; current specific expanded preprocessing command `ml-services/price-forecasting/.venv/Scripts/python.exe ml-services/price-forecasting/src/expanded_data.py` was also rejected on execution for that same unsolicited telemetry. No alternate network or execution bypass, no authorization granted for telemetry. Independent read-only streaming audit, small frozen reconstruction and tests succeeded.

## Owner actions in dependency order

1. In your ordinary trusted local PowerShell, obtain the exact Kaggle v134 file with the following guarded commands (if authentication required, sign into Kaggle using your own browser and choose **version 134, parquet/2025.parquet**, not current/newer version; save separately and check byte size). Do not log or share credentials. No published expected SHA-256; computed digest becomes the local source evidence after parity.

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform'
$root = 'ml-services/price-forecasting/data/raw/source-review-20261227'
$dest = Join-Path $root 'kaggle_v134_2025.download'
$part = "$dest.part"
if ((Test-Path -LiteralPath $dest) -or (Test-Path -LiteralPath $part)) { throw 'Existing original or partial: review first' }
Invoke-WebRequest -Uri 'https://www.kaggle.com/api/v1/datasets/download/khandelwalmanas/daily-commodity-prices-india/parquet%2F2025.parquet?datasetVersionNumber=134' -OutFile $part -TimeoutSec 180
if ((Get-Item -LiteralPath $part).Length -ne 65758648) { throw 'Unexpected original size; preserve partial and inspect' }
$py = Join-Path $PWD 'ml-services/price-forecasting/.venv/Scripts/python.exe'
& $py -c "import sys,pyarrow.parquet as pq; p=pq.ParquetFile(sys.argv[1]); print(p.schema_arrow); print('Rows:',p.metadata.num_rows)" $part
if ($LASTEXITCODE -ne 0) { throw 'Not readable Parquet; preserve partial' }
Get-FileHash -LiteralPath $part -Algorithm SHA256
Move-Item -LiteralPath $part -Destination $dest
```

2. Run the first guarded block in `README_V2.md` in trusted local PowerShell (2022–24 qualification, tests, package builder). If it fails, stop; do not change cohort to make parity pass. Upload only the verified existing V2 package folder after success, not raw files or 2025. Follow immutable notebook/working copy instructions, CPU, training enabled and final-test disabled; return the completed frozen V2 selection archive. Original V1 experiment and notebook unchanged and must not be amended (SHA-bound source). No additional validation experiment.

3. With trusted returned selection extracted to exact module ignored experiment directory and original 2025 present, qualify the holdout separately. This runs source and split checks only; no inference. Use matching recorded Python and exact dependency versions for final scoring; no pickle deserialization from untrusted download. The final evaluator requires independently recorded SHA values and explicit one-shot authorization, creates a unique final directory before scoring. If interrupted, stop for review; do not delete marker or rerun. Inspect resulting metrics, acceptance and checksums. Do not promote if source/rights gates fail. Example commands for the default run (adjust **only** if actual owner run ID differs):

```powershell
$env:PYTHONPATH = Join-Path $PWD '.venv/Lib/site-packages'
$run = Join-Path $PWD 'ml-services/price-forecasting/experiments/v2-expanded-01'
& $py ml-services/price-forecasting/src/qualify_holdout_v2.py --returned-run $run
if ($LASTEXITCODE -ne 0) { throw '2025 source/split qualification failed' }
$selectionHash = (Get-FileHash -LiteralPath (Join-Path $run 'COMPLETE.json') -Algorithm SHA256).Hash.ToLowerInvariant()
$holdoutHash = (Get-FileHash -LiteralPath 'ml-services/price-forecasting/data/prepared/expanded_v2_holdout/manifest.json' -Algorithm SHA256).Hash.ToLowerInvariant()
# After reviewing actual frozen selection, source parity and exact environment:
& $py ml-services/price-forecasting/src/evaluate_final_v2.py --returned-run $run --selection-sha256 $selectionHash --holdout-sha256 $holdoutHash --allow-final-evaluation
if ($LASTEXITCODE -ne 0) { throw 'Final evaluation interrupted or failed: preserve marker and review' }
```

The final evaluator is implemented and synthetically tested, but the actual code path after real model loading/evaluation remains unexecuted. It refuses environment mismatch. Do not run final evaluation in current managed environment. Return final report, predictions and COMPLETE manifest for verification before promotion. The evaluator emits only a **historical** forward snapshot if horizons qualify; no public deployment authorization. No 2026 data used.

## Local service start (history only)

From repo root use exact service requirements if needed, private local loopback. Historical artifact is ignored/rebuildable; no raw source required at runtime. Default absent forecast status is intentional.

```powershell
$env:M06_PRIVATE_RESEARCH='true'
& .venv/Scripts/python.exe -m uvicorn api:app --app-dir ml-services/price-forecasting/src --host 127.0.0.1 --port 8006
# After stopping (Ctrl+C):
Remove-Item Env:M06_PRIVATE_RESEARCH -ErrorAction SilentlyContinue
```

No `M06_FORECAST_SHA256` should be configured until provenance/qualification/export is independently verified. Platform gateway config ML_PRICE_FORECASTING_URL points to 8006; existing disposable browser startup remains guarded. No automated smoke tests against development DB.

Validation reporting supplement: after the completed V2 run is returned, `src/report_validation_v2.py --returned-run <actual run path> --selection-sha256 <reviewed COMPLETE.json SHA>` computes WAPE and sMAPE (ratios) plus MAE/RMSE/MASE/bias for all nine candidates by horizon and exact market, from frozen validation predictions only. It does not train, read 2025, or change selection. Actual validation-report execution pending V2 results.

## Latest checkpoint — original acquired (supersedes missing-file action)

Do not download again. Independently verified original size, SHA, Parquet row count, schema; partial full-national record comparison January–February accounted for all 1,159,463 source and mirror rows with 1,060 directional zero-bound/null pairs. Managed reviewer rejected continuation because of unsolicited Visual Studio telemetry; full report absent. 8,122 net additional mirror records; metadata shows December 31 exists only in mirror, but the full discrepancy is not proven. See 2025_SOURCE_RECONCILIATION_CHECKPOINT.md. Owner should run the updated first block in README_V2.md (national reconciliation, 2022–24 selection preparation, regressions, package builder). Retain 2025 comparison output separately and never use it for candidate selection. The separate post-selection holdout qualifier now pins exact original SHA. No real V2 package, training or final evaluation.

## Current national residual analysis (supersedes pending reconciliation)

National audit complete; independently matched December reported residuals and compared all fixed 2025 Maharashtra wheat records. All 8,122 net rows accounted (11,207 mirror-only late-month key-days, minus 3,081 original exact duplicate copies, minus two invalid original-only key-days, minus two net conflicting-record collapses). Fixed approved 50-series: 8,177/8,177 exact. Detailed evidence and stage-specific source decisions in 2025_SOURCE_RECONCILIATION_CHECKPOINT.md. No national equivalence, no actual expanded V2 parity. Actual V2 preprocessing independent of 2025, no need to repeat national audit; prior managed refusal remains for expanded source execution, owner must run README_V2.md current first block. Test suite 38 passed; no training or heldout evaluation.


## 28 December 2026 — M06 V2.1 final research disposition (supersedes earlier pending status)

Owner completed Q1/Q2/Q3 source qualification and one-shot 2025 evaluation. Agent independently verified all eight final payloads, frozen holdout identity (11,261 observations), and recomputed six metrics per horizon from stored predictions without inference. Last-observed selected at 7/14/28 days; MAE 60.502836/74.366288/95.614732, RMSE 105.036506/125.447526/157.519190, MASE 1.417617/1.791212/2.425233. All horizons fail MASE <= 1; 0 qualified, no snapshot, forecasting remains unavailable. Original sources and V2.1 workspaces preserved; exact frozen evidence copied and checksum-verified in ignored module experiments/v2.1-research-archive (210 files). Repository V2.1 rolling-std correction and 8 regression tests imported (8 passed); actual-artifact in-process history/readiness/forecast-unavailable checks passed, one existing Starlette warning. No training, repeat scoring, live browser/database verification, Git write or push. Historical-only research is not current-price or qualified forecast deployment. See ml-services/price-forecasting/reports/M06_V21_FINAL_QUALIFICATION.md for exact metrics, hashes, evidence and next task. Do not repeat 2025 evaluation. R04/G3 remain open; F01-F27 and R00-R10 and all six ML modules remain mandatory. Next: owner consolidated historical/unavailable browser acceptance; future V3 only with independently approved new evaluation period/methodology.
