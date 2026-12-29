> **CLOSED EXPERIMENT — 28 December 2026.** V2.1 source qualification and one-shot 2025 evaluation completed; all horizons failed the frozen MASE gate. Do not execute the historical training/evaluation instructions below again. The holdout is consumed. Read reports/M06_V21_FINAL_QUALIFICATION.md for the current disposition and archived evidence. Preserve all source and experiment backups.

# M06 V2 expanded selection — owner instructions

V1 notebook and experiment remain immutable. New notebook `notebooks/M06_Mandi_Price_Forecast_EndToEnd_V2.ipynb` is separately versioned. This is exploratory selection, no final holdout or deployable claim. Private research attribution and scope in `ATTRIBUTION_AND_LICENSE.md`, `reports/V2_PROTOCOL.md` and `data/prepared/expanded_v2/source_review.json` (generated, never guessed). The original 2025 file has been acquired and checksum-verified; national source reconciliation is complete but national parity failed; the fixed 50-series wheat cohort has exact 2025 source parity and the expanded selected 2025 holdout is not qualified. Do not upload unqualified data or run holdout.

## Local qualification + package generation

Only the owner should rerun the source qualification in a trusted local environment because managed execution was blocked by unsolicited unrelated telemetry. Use repository root, existing Python module venv plus root dependency site-packages, no database, no network downloads for 2022–24. Stop if any command fails. The builder refuses to label incomplete data as ready and never overwrites an existing folder.

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform'
$env:PYTHONPATH = Join-Path $PWD '.venv\Lib\site-packages'
$py = Join-Path $PWD 'ml-services\price-forecasting\.venv\Scripts\python.exe'
try {
    # Selection uses 2022-24 only; never incorporate 2025 audit results.
    & $py ml-services/price-forecasting/src/expanded_data.py
    if ($LASTEXITCODE -ne 0) { throw 'Source qualification failed; inspect source differences before continuing' }
    & $py -m pytest ml-services/price-forecasting/tests -q
    if ($LASTEXITCODE -ne 0) { throw 'Regression tests failed' }
    & $py ml-services/price-forecasting/src/build_v2_package.py
    if ($LASTEXITCODE -ne 0) { throw 'Real-data preflight/package verification failed' }
} finally { Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue }
```

Ready folder only on success: `D:\workspace\krishinect-m06-expanded-v2-ready`. Inspect printed actual state/commodity/market coverage, source parity, horizon and fold counts and verify exact payload hashes; no raw dataset or 2025 data included. Transfer the contents (not an extra nested directory) into Google Drive `MyDrive/KrishiNect/M06/updates/v2-expanded/`. Do not move or change any original V1 folder. Make a separate editable notebook copy named `M06_Mandi_Price_Forecast_EndToEnd_V2_WORKING.ipynb` (outside or alongside immutable source). Runtime CPU, preferably standard RAM; no GPU needed. In Colab mount Drive, run dependency install if needed, restart runtime, then run all preflight cells with flags false. Verify manifest first, source scope, counts/folds and tests. Python 3.13 and dependency versions pinned to successful V1 environment; if Colab version changes, stop and report resolver incompatibility rather than silently changing dependencies. No package-wide installation locally necessary.

After preflight succeeds, in WORKING copy set `RUN_TRAINING=True`, leave `RUN_FINAL_TEST=False`, set run ID (default `v2-expanded-01`), run all. Only this flag allows fitting. 9 candidates x 3 horizons, 3 rolling-origin training folds per candidate and one refit; 72 trained fits (6 trained candidates x 3 x 4), CPU 2 threads each. Runtime estimate before actual cohort: approximately 15–60 minutes, potentially longer with 250 series, 2–4 GiB working memory excluding dataset verification/Colab base. No promise until actual counts and elapsed time. If disconnected, reconnect and use same run ID and identical deps/config; completed CV and validation directories rehash and skip, interrupted candidate stage remains ignored. Never delete original .pending directories or alter completed files. New ID only when intentionally creating another experiment; no repeated validation tuning.

Return entire `experiments/v2-expanded-01/` (including CV folds and validation predictions, all six fitted models per horizon, identity/policy, cv locks, subgroups, selection, COMPLETE manifest; ignore dot-prefixed interrupted staging directories) as one ZIP. No 2025 output. Verify `COMPLETE.json` hashes; keep Drive and Downloads backups.

The original v134 2025 file is now present; see `reports/2025_SOURCE_RECONCILIATION_CHECKPOINT.md` for verified identity, completed national accounting, detailed December residuals and exact fixed-cohort comparison. National/detailed 2025 reports stay local and must not be used to decide series or candidate models. Once owner returns frozen V2 completed selection and national source reconciliation is reviewed, `src/qualify_holdout_v2.py --returned-run <verified-run-path>` separately checks 2025 source parity, V1 holdout identity and V2 feature/split lineage without scoring. Final evaluation is not implemented in this selection notebook and must be a separately authorized task.

## M06 final workflow

After owner returns actual V2 frozen selection and reviews the 2025 source reconciliation, see `reports/M06_COMPLETION_CHECKPOINT.md` for guarded source qualification and one-shot final evaluation. This is separate from the immutable original and V2 selection notebooks. The V2 notebook deliberately never scores the holdout; the evaluator records STARTED/COMPLETE, validation winner, metrics, per-series coverage, raw predictions and a gated historical as-of export. No actual final run yet.
