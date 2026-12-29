# M05 model card - verified standalone persistence candidate

Version 3.0.0; deterministic, untrained baseline. Original imported Colab model card and metadata remain checksum-pinned under `experiments/v3-final-persistence/`. This companion card records independent qualification and live HTTP evidence; no modification of imported artifacts.

## Intended use and evidence

Estimate the next-day daily mean volumetric water content at 50 cm using the origin-day measured daily mean at the single Berambadi/Bechanahalli monitored site in Karnataka. Source Zenodo DOI 10.5281/zenodo.22115379, CC BY 4.0; see ATTRIBUTION_AND_LICENSE.md for publisher attribution, sensor/repair scope and transformations. The measurement input is VWC percent, based on at least 72 valid 15-minute observations in the local IST day. Formula: estimated next-day VWC = observed origin-day VWC. No fitted parameters, weather forecast, irrigation prescription, moisture threshold, farm/crop/soil generalization, calibrated interval or quantity requirement. Valid payload bounds are physical checks, not evidence of validation at extreme values. Caller must establish measurement quality/site; numeric API cannot authenticate origin or sensor conditions.

## Selection and verification

Original v1 favored persistence; v2 residual comparison motivated by v1 results, CV-locked shallow Random Forest failed all validation gates and passed training-CV improvement only (five of six failed). Huber was not retrospectively selected. No trained candidate qualified. Imported archive 39 files, SHA-256 `cf8b4af41632e5332a6c2169b79d133ee84dcb9949104b4c5e5070e0a87a9a70`; ZIP CRC passed, original backup retained. All 15 raw publisher checksums, 5 v1 checkpoint checksums, 10 v2 artifact checksums, 14 v3 completion links, 5 export manifest links verified. V2 CV folds/trials/means/selection and validation predictions/metrics/seasonal bootstrap gates reconciled without fitting; no per-fold candidate prediction rows exist, so each candidate CV fold metric itself is not independently reproduced. Saved 537 held-out rows matched exact frozen identities, input and target, 2024-01-03 through 2025-06-29. No holdout inference repeated.

| Period | N | MAE (pp) | RMSE (pp) | R2 | Bias (pp) |
|---|---:|---:|---:|---:|---:|
| Held-out | 537 | 0.3814847145 | 0.7336265562 | 0.9520850544 | -0.0058329454 |
| Monsoon (Jun-Sep) | 148 | 0.2987119932 | 0.3783788651 | 0.9787118964 | 0.0561303491 |
| Non-monsoon | 389 | 0.4129766495 | 0.8297619621 | 0.9420957620 | -0.0294076692 |
| 2024 | 359 | 0.4211467038 | 0.7909610090 | 0.9562690218 | -0.0067142526 |
| 2025 partial | 178 | 0.3014922753 | 0.6015911491 | 0.9114949291 | -0.0040554775 |

Residual = prediction minus observation. Median absolute error 0.2135416667 pp, P90 0.7885416667 pp, P95 1.338125 pp; min residual -5.221875 pp, max 2.5739583333 pp, 165 underestimates, 370 overestimates, 2 exact. These empirical errors are not calibrated prediction intervals. Rapid moisture changes may be poorly captured; no agronomic risk threshold established. The v2 repeated validation is exploratory; independent held-out only after candidate frozen.

## Standalone verification

68 automated tests passed, 0 failed/skipped, 1 existing Starlette TestClient deprecation warning; 47 new service tests and 21 existing data/experiment tests. Actual localhost port 8005: 3 GET 200, 12 exact reference POST 200, 4 boundary/repeat POST 200, 9 invalid POST 422 (28 checks), actual uvicorn logs correlated. Exact reference error 0.0. Runtime verifies eight independently pinned serving artifacts and all 12 reference probes at startup; unavailable/tampered artifact fails readiness (503), liveness remains 200. No joblib deserialization, training dependency or database required at runtime. Standalone checkpoint qualified for stated measurement scope only. Platform integration, separate agronomic screening, deployment and R04/G3 acceptance remain pending.

See `standalone_qualification.json` for machine-readable evidence, `../INFERENCE_CONTRACT.md` for API contract.
