# M04 — historical regional yield estimation

Imported exact original Colab notebook, source helpers, completed working notebook (private, ignored), raw and prepared data (ignored), frozen manifests and completed Colab run in `experiments/des_1997_2023_v1/`. The original upload README is `reports/COLAB_UPLOAD_README.md`; `PACKAGE_MANIFEST.json` describes the original external upload package, not this augmented module. Verify that original at `D:/workspace/krishinect-m04-upload` and use `verify_completed_run.py` here. No retraining.

Owner-reported training was completed; local saved-metric verification reproduced R² 0.949391065116379, MAE 0.6065263385814844 t/ha, RMSE 1.9386519420903492 t/ha on 16,762 supported held-out records. See `reports/` and `ATTRIBUTION_AND_LICENSE.md`. Historical private offline qualification only; previous source-rights gate for private cloud processing remains unresolved, regardless of owner-executed Colab run. Public redistribution and commercial deployment are not authorized. No current-season, future-year or individual-farm prediction. Supported years 2017–2022 inclusive, frozen 1997–2016 training history, qualified region/crop/season only; no calibrated intervals.

## Verification
From repository root:
```powershell
.\.venv\Scripts\python.exe ml-services/yield-prediction/verify_completed_run.py
.\.venv\Scripts\python.exe -m pytest ml-services/yield-prediction/tests -q -p no:cacheprovider
```
Saved prediction metrics are recomputed, not a new test inference. The standalone service fails readiness until pinned artifact and exact serialization dependencies pass. Managed environment has sklearn 1.9.0, NumPy 2.5.1, pandas 3.0.5 and joblib 1.5.3; exact Colab environment not available. Package installation was blocked by managed egress review. From module, owner creates a Python 3.13 isolated runtime (if installed):
```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-service.txt
.\.venv\Scripts\python.exe verify_completed_run.py --parity
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe -m uvicorn service:app --app-dir src --host 127.0.0.1 --port 8004 --workers 1 --limit-concurrency 8
```
Do not weaken version/hash checks if packages are unavailable. Only after real 12-reference parity passes, use `/health`, `/health/ready`, `/metadata`, `POST /predict` with state/district/crop/season/year. Reject unknown combination, out-of-horizon year, unknown fields; 503 if unavailable. API is private, not an RBAC boundary; platform integration deferred. No raw data or artifact distribution.

## Standalone acceptance update

Owner verified exact dependencies under Python 3.13.17, 12 stored reference predictions and 9 regression tests (4.48 s, existing Starlette warning). Agent queried running 127.0.0.1:8004: three GET 200 exact payload, twelve reference POST 200 (max absolute error 8.881784197001252e-16), seven malformed/unsupported/out-of-horizon POST 422. Response metadata and null interval match pinned artifact, `1.0.0-candidate`. Standalone historical inference checkpoint accepted. No platform integration, future-year claim, cloud/public/commercial source clearance, or retraining.
