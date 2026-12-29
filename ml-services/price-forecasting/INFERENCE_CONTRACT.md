# M06 inference contract

Private research only, local service default port 8006. Enable `M06_PRIVATE_RESEARCH=true` only in a trusted private environment. Default disabled even if the source artifact exists. No public/commercial clearance. Backend routes farmer-only; do not expose standalone port publicly.

| Method | Standalone | Authenticated gateway |
|---|---|---|
| GET | /health | — |
| GET | /health/ready | — |
| GET | /metadata | /api/v1/price-forecasting/metadata |
| GET | /support | /api/v1/price-forecasting/support |
| GET | /history?series_id=... | /api/v1/price-forecasting/history?series_id=... |
| POST | /predict | /api/v1/price-forecasting |

Series ID is a 64-character lower-case SHA-256 composite identity. Discovery reports each exact state, district, market, commodity/code, variety and grade and forecast-supported horizons separately. Valid POST requires integer horizon 7, 14, or 28, exact series ID, no extra fields. Forecast response after qualification has positive forecast price, unit INR/quintal, as-of origin, target week, last observed week, model version, candidate, source note and null interval. Forecast artifact is an immutable as-of **historical snapshot**. It is never a current forecast; date and cutoff displayed explicitly. History returns actual source-derived weekly medians, counts and cutoff (no interpolation or fabricated missing values).

Current forecast status unavailable: readiness and syntactically valid prediction return 503. Unsupported series/horizons return 422 where an applicable artifact exists. Missing/tampered files fail closed. Historical-only mode still allows metadata/support/history if historical artifact checksum matches; history is not forecast readiness. HTTP client bounded, no redirects or environment proxies; failures sanitized to 422/502/503. Gateway checks response series and horizon identity. No field or account data persisted by M06; market observations are shared research data, not user records.

Source artifacts in ignored `artifacts/`. History built reproducibly by `src/build_history.py` from two hash-pinned frozen V1 CSVs. SHA-256 `8bd030da3decf0b7e5736580e4ecd95f34da89d1238bee311e25e15e56255091`, 379,227 bytes. Forecast release is fail-closed: a snapshot checksum alone is insufficient. After separately approved, completed V2.1 one-shot evaluation, review the immutable evaluation evidence and curate `forecast-v2.json`, `COMPLETE.json`, `evaluation.json` and `STARTED.json` together. Explicitly pin the reviewed snapshot SHA-256 via `M06_FORECAST_SHA256` and final completion SHA-256 via `M06_FINAL_COMPLETE_SHA256`. The service verifies the final manifest and linked evidence hashes, frozen V2.1 selection/run identity, holdout identity, snapshot inventory and passing final qualification flags for every published horizon. No automatic promotion or arbitrary pickle load in serving. Do not set either forecast pin while eligibility, final evaluation or owner review is pending; historical-only research remains available independently.


## 28 December 2026 — M06 V2.1 final research disposition (supersedes earlier pending status)

Owner completed Q1/Q2/Q3 source qualification and one-shot 2025 evaluation. Agent independently verified all eight final payloads, frozen holdout identity (11,261 observations), and recomputed six metrics per horizon from stored predictions without inference. Last-observed selected at 7/14/28 days; MAE 60.502836/74.366288/95.614732, RMSE 105.036506/125.447526/157.519190, MASE 1.417617/1.791212/2.425233. All horizons fail MASE <= 1; 0 qualified, no snapshot, forecasting remains unavailable. Original sources and V2.1 workspaces preserved; exact frozen evidence copied and checksum-verified in ignored module experiments/v2.1-research-archive (210 files). Repository V2.1 rolling-std correction and 8 regression tests imported (8 passed); actual-artifact in-process history/readiness/forecast-unavailable checks passed, one existing Starlette warning. No training, repeat scoring, live browser/database verification, Git write or push. Historical-only research is not current-price or qualified forecast deployment. See ml-services/price-forecasting/reports/M06_V21_FINAL_QUALIFICATION.md for exact metrics, hashes, evidence and next task. Do not repeat 2025 evaluation. R04/G3 remain open; F01-F27 and R00-R10 and all six ML modules remain mandatory. Next: owner consolidated historical/unavailable browser acceptance; future V3 only with independently approved new evaluation period/methodology.
