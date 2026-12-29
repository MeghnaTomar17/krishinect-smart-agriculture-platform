# M06 model card — qualification pending, private historical research

## Intended use and data

Research into historical weekly modal mandi prices, INR/quintal, within the source-compared historical datasets. V1 runtime discovery remains limited to the 50 Maharashtra wheat series; V2.1 evaluated the separately frozen 250-series cohort across five states and four commodities. No current price observation, individual farm estimate, guaranteed sale price, decision-grade forecast or public/commercial deployment clearance. Source: DMI/AGMARKNET, original Kaggle compiler v134, pinned HF mirror. See attribution and dataset audit. Weekly median of at least three valid daily modal prices is not a weighted transaction price.

## Actual V1 evidence

Training 2022–23, validation 2024. V1 winners and reported metrics:

| Horizon | Winner | MAE | RMSE | MASE | Observations |
|---|---|---:|---:|---:|---:|
| 7 d | Last observed | 80.378824 | 114.301310 | 1.252348 | 850 |
| 14 d | Last observed | 93.162819 | 130.579745 | 1.465036 | 823 |
| 28 d | Random Forest | 104.208757 | 134.965261 | 1.710219 | 762 |

Nine baseline scores independently recomputed at previous checkpoint; trained scores stored and hash-linked, not independently rerun. MASE denominator uses valid adjacent weekly differences in training, not horizon-specific persistence/seasonal-naive loss. All V1 winners exceed MASE 1; 28-day RF improves MAE by only 4.54% over last observed with worse bias. No final model selected for release.

The completed predeclared V2.1 comparison included: 9 candidates including last observed, seasonal-naive, exponential smoothing, Ridge residual, two RF variants, LightGBM and XGBoost variants. Chosen before holdout, no Extra Trees expansion or post-hoc hyperparameter trial; this bounded candidate set is justified by prior validation and fixed CPU budget. V2.1 froze 250 candidate series and completed 72/72 trained fits; the final 2025 evaluation is reported below. Final gate (see `src/evaluate_final_v2.py`): frozen winner only, positive forecasts, MASE <=1, MAE/RMSE no worse than both benchmarks; non-persistence candidates must pass the six already frozen relative gates. WAPE, sMAPE as ratios, bias, per-series performance and all holdout predictions persisted. No retrospective switching. No calibrated intervals.

## Runtime

Default private research disabled; forecast readiness 503 until a qualified, operator-pinned snapshot is present. Historical artifact contains 50 exact series, 6,563 observed weekly medians through 2024-12-29. No raw training data or serialized executable models required by service. Future final workflow can export a fixed **historical** snapshot based on complete observations through 2025-12-28, origin 2026-01-04, 7/14/28 nominal days. There is a conservative one-week input lag plus horizon; no 2026 observations used, no current-season claim. Only supported V1 series with holdout representation, complete inputs and passing horizon are emitted. Expanded cohort runtime discovery awaits separate reviewed inventory. No dynamic inference or extrapolation to today. Candidate binaries/metrics remain in frozen experiment; promoted snapshot is a checksum-pinned output of actual model inference, not an arbitrary model runtime.

## Current acceptance

Historical artifact and fail-closed service tested. V2.1 one-shot final evaluation is complete; no horizon passed the frozen criteria. No forecast artifact exists and M06/G3 remain open.


## 28 December 2026 — M06 V2.1 final research disposition (supersedes earlier pending status)

Owner completed Q1/Q2/Q3 source qualification and one-shot 2025 evaluation. Agent independently verified all eight final payloads, frozen holdout identity (11,261 observations), and recomputed six metrics per horizon from stored predictions without inference. Last-observed selected at 7/14/28 days; MAE 60.502836/74.366288/95.614732, RMSE 105.036506/125.447526/157.519190, MASE 1.417617/1.791212/2.425233. All horizons fail MASE <= 1; 0 qualified, no snapshot, forecasting remains unavailable. Original sources and V2.1 workspaces preserved; exact frozen evidence copied and checksum-verified in ignored module experiments/v2.1-research-archive (210 files). Repository V2.1 rolling-std correction and 8 regression tests imported (8 passed); actual-artifact in-process history/readiness/forecast-unavailable checks passed, one existing Starlette warning. No training, repeat scoring, live browser/database verification, Git write or push. Historical-only research is not current-price or qualified forecast deployment. See ml-services/price-forecasting/reports/M06_V21_FINAL_QUALIFICATION.md for exact metrics, hashes, evidence and next task. Do not repeat 2025 evaluation. R04/G3 remain open; F01-F27 and R00-R10 and all six ML modules remain mandatory. Next: owner consolidated historical/unavailable browser acceptance; future V3 only with independently approved new evaluation period/methodology.
