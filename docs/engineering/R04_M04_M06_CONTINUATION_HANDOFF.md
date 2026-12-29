# R04 M03 preservation, M04 consolidation, M05/M06 qualification — 27 December 2026 IST

Baseline verified `main` at `776e68f` tracking `origin/main`, initially clean. Actual stabilization commits `62d2021`, `18651d5`, `776e68f` recorded; no Git write/push, platform source, DB or M01/M02 change. Complete F01–F27 and R00–R10 remain intact. R04 and G3 are NOT accepted.

## M03 preservation

`ml-services/disease-detection/experiments/cnn_v1/runs/continuation_from_run_20261216_153918` and `Downloads/continuation_cnn/continuation_from_run_20261216_153918` both 75 files, all relative file hashes match; selected CNN checkpoint hash `9728e6e1c8c098c7fce1ca4e6fff8efe4d32319d6e475102e871120f7d884076`. All 5 export manifest SHA-256 match, canonical 52,448-row combined and per-split manifests match (train 36,715, validation 7,873, test 7,860). Raw CSV hash differs from canonical serialization by design. Notebook `04_m03_consolidated_continuation.ipynb`, `src/service.py`, `src/inference.py`, model card and inference contract present, unchanged. No restore needed, backup unchanged, no inference/evaluation/training rerun. Historical held-out accuracy 98.5369%, macro-F1 98.1144% remains prior evidence.

## M04

`ml-services/yield-prediction/` now contains original immutable upload notebook and helpers, original uploaded attribution/audit, packet manifest, completed working notebook (ignored; exact SHA-256 `5ff4842c0b9a64ae139ba2cf53a829eb3d27cf4b89009a4e997501f504921f99`), raw and prepared data (ignored), full 28-entry completed experiment (ignored), compact aggregate reports and service/tests. Both external source folders and Downloads archive preserved. The earlier prep notebook remains in external backup; uploaded original is authoritative for the completed run. Exact-byte `.gitattributes` preserves source hashes. Original package verifier runs against separate immutable upload workspace; augmented module uses `verify_completed_run.py`.

- ZIP SHA-256 `3547980f6f45870396c9a3f451022beaf730652f74e3e396b5dccdcf611eaace`, CRC clean; 17 original upload entries verified, six candidate models/markers, 12 final and 3 export hashes verified. Source CSV and split/feature/code hashes match run identity; validation-only winner RF. Selected model digest `bd4ef2aa4dc69dd8ef7102676f5a4cbf2ab3e4c4df584cad429664284d9e0144`; exported bundle digest `cfad0c720d311e6c5b6abccfaa6a735d0c2b3e602b3d91b492c3e02c47e6ecf8`. No model refit.
- Full clean 147,991 rows: train 107,192 / val 19,946 / test 20,853. Supported: 82,589 / 17,277 / 16,762; 7,500 series. Exact heldout IDs, observed yields and residuals checked against frozen data. Saved metrics recomputed: R2 0.949391065116379, MAE 0.6065263385814844 t/ha, RMSE 1.9386519420903492 t/ha, bias -0.20837779061251807 t/ha. RF validation MAE .556681380469953. No full heldout inference repeated.
- Local 9 tests passed in 5.88s (one Starlette TestClient deprecation warning); six existing helper, three new service tests (mock contract, invalid/tampered, unready). `verify_completed_run.py` passed; optional `--parity` failed closed before joblib load because scikit-learn 1.9.0 / numpy 2.5.1 / pandas 3.0.5 / joblib 1.5.3 differ from Colab 1.6.1 / 2.4.6 / 2.2.3 / 1.6.0. Dependency install blocked by managed auto-review (unrelated telemetry host, not authorized). No workaround or unsafe version bypass. Owner installs exact compatible runtime and runs 12-reference parity per module README before readiness accepted. Service implemented, actual trained-model inference pending; no live HTTP service started.
- Scope historical district/crop/season 2017–2022, frozen training history through 2016, no contemporaneous outcome/weather/area features. Publication vintages unknown; no farm or current-season prediction or interval. Previous licensing gate remains unresolved despite owner-completed training; retain ODC-By attribution and private offline research, no claim of private cloud clearance or public/commercial distribution. Row-level exports, raw/derived inputs, executed working notebook, heldout scatter and model binaries ignored. No new cloud processing.

## M05/M06 actual source acquisition

M05 Zenodo DOI 10.5281/zenodo.22115379 metadata and published MD5/size verified for 2017, 2019, 2020 files (65,380 rows total), 3 of 15 files. CC BY 4.0 record, single Berambadi/Bechanahalli site in Karnataka, 15-minute native observations, 5 and 50 cm, 15 cm from 2021, January 2016–June 2025; 2025 partial. Missing annual data, README, events/repair logs and sensor-unit/timezone/intervention metadata prevent final qualification. Alternative DOI 10.48804/FQAAAM not reachable through research tool. See `ml-services/irrigation-engine/README.md`, source manifest and single gated M05 notebook. Conditional modelling workflow prepared, syntax checks pass, no full-data preflight or training/holdout done.

M06 Hugging Face revision `62ad5b49bc00c60b6303ddf3d74ea0718addb59b`; 2022 Parquet 49,824,082 bytes verified published LFS digest; 2023–26 not acquired. Public card `other`, zero-byte LICENSE, claims upstream GODL-India and Kaggle aggregation; no unit column advertised. Need original unit evidence, aggregation/identity/rights and actual completeness/cutoff. PyArrow unavailable; no actual row/series audit. M06 single notebook has guarded source/filtered-read qualification, intentionally stops before model training pending qualification. Full model cells not implemented. No claims of forecasts, intervals or results. See module README. Managed auto-review stopped both subsequent acquisition and dependency install after detecting unrelated Visual Studio telemetry endpoint; cannot authorize or bypass that transfer. Owner can perform intended source-only acquisition in their normal environment; no new network requests attempted after rejection.

## Owner acquisition and exact transfer workflow

In local PowerShell use only the explicit publisher URLs from the pinned source manifests. The following loop verifies existing files and downloads missing files into a new `.part` path, validates byte count/published digest before rename; it will not overwrite prior files. Review network destinations and stop if unrelated telemetry appears. Do not run M06 training or upload its data until source chain/units rights clarified.

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform'
$ErrorActionPreference = 'Stop'
foreach ($module in @('irrigation-engine','price-forecasting')) {
    $root = Join-Path $PWD "ml-services/$module"
    $manifest = Get-Content -LiteralPath (Join-Path $root 'source_manifest.json') -Raw | ConvertFrom-Json
    $raw = Join-Path $root "data/raw/$($manifest.source)"
    New-Item -ItemType Directory -Path $raw -Force | Out-Null
    foreach ($entry in $manifest.files.PSObject.Properties) {
        $name = $entry.Name; $spec = $entry.Value
        if ($name -ne [IO.Path]::GetFileName($name)) { throw 'Unsafe filename' }
        $dst = Join-Path $raw $name; $part = "$dst.part"
        $candidate = $dst
        if (-not (Test-Path -LiteralPath $dst)) {
            if (Test-Path -LiteralPath $part) { throw "Existing partial file; review: $part" }
            Invoke-WebRequest -Uri $spec.url -OutFile $part -TimeoutSec 300
            $candidate = $part
        }
        if ((Get-Item -LiteralPath $candidate).Length -ne $spec.bytes) { throw "Length mismatch: $name" }
        $algorithm = if ($spec.sha256) { 'SHA256' } else { 'MD5' }
        $expected = if ($spec.sha256) { $spec.sha256 } else { $spec.md5 }
        if ((Get-FileHash -LiteralPath $candidate -Algorithm $algorithm).Hash.ToLower() -ne $expected) { throw "Hash mismatch: $name" }
        if ($candidate -eq $part) { Move-Item -LiteralPath $part -Destination $dst }
        Get-FileHash -LiteralPath $dst -Algorithm SHA256 | Select-Object Hash,Path
    }
}
```

Code-only, verified partial-qualification transfer packages (no raw data) are `D:\workspace\krishinect-m05-qualification-upload` (20,082 bytes) and `D:\workspace\krishinect-m06-qualification-upload` (11,347 bytes). Each contains README, source_manifest.json, requirements-colab.txt, notebooks/one notebook, PACKAGE_MANIFEST.json. Verify each file against its PACKAGE_MANIFEST before upload. These are NOT complete training packages. Do not claim otherwise. For M05 once all files acquired, reviewed, and private processing cleared, copy only publisher files under `MyDrive/KrishiNect/M05/data/raw/zenodo-22115379/`; upload code package contents to `MyDrive/KrishiNect/M05/`. M06, only after rights and unit clarification, use corresponding `MyDrive/KrishiNect/M06/data/raw/hf-62ad5b4/`. Keep immutable original notebook untouched, save editable copy outside package, mount Drive, install `%pip install -r /content/drive/MyDrive/KrishiNect/M05/requirements-colab.txt` (or M06). CPU default; 2 threads, no broad search. Run with training/final flags false; review verified docs, schema, coverage and splits. M05 set SOURCE_REVIEW_ACCEPTED and MEASUREMENT_SCHEMA_APPROVED only after evidence; then RUN_TRAINING True, RUN_FINAL_TEST False; review validation selection; then owner sets RUN_FINAL_TEST True. Resume same run ID/environment, one session, completed candidates reused; interrupted final holdout requires manual review. Download entire experiments/v1 folder and checksums. M06 stops after qualification; extend same notebook with training/export only after actual source review. No full local training; no validated M05/M06 test metrics.

Next task: owner resolves M04 exact dependency install and parity first; acquire missing M05/M06 data and qualify actual units/rights/cadence before full notebook execution. M03/M04 platform integration deferred, M05/M06 training pending, R04/G3 open. No redesign or platform edits.

## R04 continuation verification update - 27 December 2026 IST (supersedes earlier checkpoint)

**M04 standalone checkpoint accepted for historical regional candidate only.** Owner verified Python 3.13.17 module venv with exact dependencies, 12 stored reference predictions, 9 tests in 4.48 s (one existing Starlette warning; unique ignored basetemp resolved fixture permission issue). Independently queried running local 127.0.0.1:8004 service: GET /health, /health/ready, /metadata all 200 and exact expected payload; 12 POST /predict all 200, reference parity max absolute error 8.881784197001252e-16 t/ha; response version `1.0.0-candidate`, unit tonnes/hectare, scope/limitations exact, prediction interval null. Seven invalid input cases (missing crop, unknown field, string year, blank district, unknown historical combination, year 2027, year 2016) all HTTP 422. Metadata matches pinned RF digest, 7,500 combinations, recorded metrics; no full holdout rerun, no service restart. Platform integration, source-rights caveats, public/commercial clearance remain pending. No change to existing qualified artifact.

**M05** ten of 15 files independently verified; 6 annual CSVs, 167,965 measured rows (2016/17/19/20/22/23), 792 partial eligible training and 648 validation rows, no holdout. Publisher README defines VWC percent, precipitation mm/15 min, IST; repair log confirms depth corrections, data withholding and sensor changes; rainfall event catalogue is not irrigation intervention ground truth. Full review still pending missing 2018/2021/2024/2025 CSVs and events_metadata.csv (partial preserved). Source audit in `ml-services/irrigation-engine/reports/source_audit.json`; no thresholds, multi-site claims or irrigation need labels. New shared `src/moisture_data.py` and two tests, preflight computed actual partial features; one notebook retains validation-only selection and gated final.

**M06** 2022 only, 1/5 annual files. Official AGMARKNET manual (https://agmarknet.gov.in/DailyDataEntry/UserManual.pdf, section 4.2.1.1.2) distinguishes standard units Rs/quintal and Rs/number and local conversions; not defensible to assume a universal price unit. Government open data license (https://www.data.gov.in/sites/default/files/Gazette_Notification_OGDL.pdf) permits reuse of covered data subject to attribution/non-endorsement; upstream Kaggle rights, mirror aggregation and exact series mappings not yet qualified. Real parquet audit remains blocked without PyArrow and remaining files; no actual cutoff claim. Completed **conditional** model workflow in same notebook, not training-ready: approved exact series/unit mapping, weekly median of at least 3 observed reporting days, features through previous completed Sunday, 1/2/4 week targets, 2022-23 training, rolling origins in 2024 validation, 2025 holdout, 2026 date coverage separately. Persistence/seasonal naive/fixed-alpha exponential smoothing/RF/LightGBM/XGBoost, training-only series selection and MASE scales, per-horizon winner freeze, checkpoint/export/held-out gate implemented. No calibrated intervals; no observed current price claim. Three deterministic fixture tests passed; no training or actual data qualification claimed.

**Local verification** 5 new tests passed in 3.56 s. Initial setup 3 passed, 2 errors due nonexistent ignored basetemp parent; created parent and reran with unique directory, no assertions weakened. Both notebooks compile. Network auto-review stopped further publisher downloads and isolated PyArrow installation because of unrelated Visual Studio telemetry with unspecified payload. No circumvention or subsequent network retry; unauthorized telemetry is not necessary to task. Owner must acquire only pinned publisher data and install allowed dependency normally (do not authorize unrelated disclosure). Preserve partial `.part` file; if owner wishes to retry, move it to a separate uniquely named backup before using the documented acquisition loop. Do not delete it or overwrite source. M05 5 files missing; M06 4 files missing. Current code-only packages (supersede v1; old folders preserved): `D:\workspace\krishinect-m05-qualification-upload-v2` 27,764 bytes, seven payloads verified; `D:\workspace\krishinect-m06-qualification-upload-v2` 26,781 bytes, six payloads verified. Both contain notebook, requirements, source manifest, helper, tests, README (M05 aggregate audit additionally), package hashes; no raw data. Not training-ready until full source preflight and rights gates.

### Single owner action list

1. Complete existing pinned acquisition loop above. M05 `events_metadata.csv.part` exists; preserve it under a unique backup name in the ignored raw directory before retry; never overwrite existing verified files. Use only explicit manifest URLs. Verify each published digest. Update local_sha256 in manifests after verification.
2. For M06 existing isolated venv, install PyArrow with `ml-services/price-forecasting/.venv/Scripts/python.exe -m pip install pyarrow` only via permitted normal dependency access. Review actual Parquet dates, identities, cadence, license/aggregation and units with publisher evidence; no assumption. Provide `data/prepared/approved_series.csv` exact State,District,Market,Commodity,Commodity_Code,Variety,Grade,series_id,unit rows, unique identities and one unit, bounded state/cohort. No guessed units or invented data.
3. Once qualified, upload verified v2 code package contents to `MyDrive/KrishiNect/M05` or `M06`; upload verified annual/source files to `data/raw/zenodo-22115379` or `data/raw/hf-62ad5b4` respectively. Update manifests and recompute package checksums if any file changes. M06 approved mapping goes in `data/prepared`. Preserve immutable original notebook; create editable working copy. Install requirements via `%pip install -r /content/drive/MyDrive/KrishiNect/M05/requirements-colab.txt` or M06. CPU runtime, 2 threads, one session/run ID. Set source review and measurement/units gates only after complete evidence. Run with RUN_TRAINING=False and RUN_FINAL_TEST=False to inspect preflight, counts, splits and eligibility. Only then RUN_TRAINING=True and final flag false. Review validation winner; then set RUN_FINAL_TEST=True once. On interruption reuse same identity/run ID, do not silently rerun interrupted holdout. Download complete experiment folder and verify final hashes. No full local model training or final held-out evaluation performed.

Next dependency: complete M05 acquisition/full preflight and source review, then M05 owner Colab; M06 full data/units/rights qualification and preflight, then M06 owner Colab. M04 standalone closed; M03/M04 platform integration pending; R04/G3 open. All six mandatory modules and F01-F27/R00-R10 unchanged. No platform, DB, original artifact, Git write or push.

## Full acquisition and qualified M05 preflight - 27 December 2026 IST (latest)

Owner acquired remaining files, preserved partial backup; agent independently rehashed all 15 M05 files (17,801,456 bytes) against publisher MD5 and local SHA-256, all five M06 Parquet against pinned SHA-256 (246,550,680 bytes). No network transfer or dependency installation needed: existing isolated PyArrow 27.0.0 used for streaming M06 audit and repository Python 3.12 pandas for the bounded offline cohort. Prior acquisition/access blockers resolved. M04 standalone accepted at previous checkpoint, unchanged. M01-M03, platform, databases, backups and complete master scope unchanged. R04/G3 not accepted; M05/M06 training and M03-M06 platform integration pending.

### M05 qualified for private Colab research, no training yet

Publisher Zenodo DOI 10.5281/zenodo.22115379 version v4, published August 26 2026, curator Sathyanarayan Rao IISc, CC BY 4.0 confirmed in record and license terms https://creativecommons.org/licenses/by/4.0/. Publisher README has a different citation DOI; use pinned record and retain original README. Attribution, modifications, no implied endorsement and terms in `ml-services/irrigation-engine/ATTRIBUTION_AND_LICENSE.md`. All ten annual files have unique sorted 15-minute timestamps. Actual measured rows 286,062, 944 rainfall events, eight repair log entries, no core VWC values outside 0-100 and no negative rainfall in source. Data span Jan 2016-June 2025; missing intervals and sensor depth corrections documented. Single Berambadi/Bechanahalli site, 50 cm VWC percent, 5 cm input, IST, rainfall mm/15 min. No intervention labels or validated soil/crop irrigation threshold, no inference of actual irrigation need or applied dosage; 2025 partial year.

Full preflight with fixed coverage, exact next-day target and no future observation features: 1,118 train (2016-01-06 to 2021-07-31 target dates), 651 validation (2022-01-03 to 2023-12-30), 537 holdout (2024-01-03 to 2025-06-29), total 2,306. Frozen data in ignored `ml-services/irrigation-engine/data/prepared/{features.csv,split_manifest.csv,manifest.json}`. SHA-256 of features `7242891176f1e699cd048f77909e1516b416a5127b17dd3af6d22b184d6f061e`; split `7b7e92f2c6cd5dd750b4f8a5a3ac753723c11c3943d5831565f624f95a10d4ac`. `src/preflight.py` independently verifies source and frozen file integrity, exact membership and feature numeric parity; existing freeze not silently overwritten. `reports/source_audit.json` aggregate evidence; source changes not introduced. Notebook all four code cells executed with training and final test disabled. Fixed checkpoint identity to bind immutable notebook and feature manifest rather than unstable model object repr. Three M05 correctness tests pass including frozen file tamper case. No fitting/holdout scoring.

**Training-ready package** `D:\workspace\krishinect-m05-colab-ready-v3` 18,276,184 bytes (29 payload files + manifest), all 29 digest/size checks passed. Full data 15 files, original source metadata, immutable notebook, helpers/tests, attribution, frozen prepared rows and manifest, requirements and aggregate audit, package verifier. No old partial backup, experiments or runtime files copied. The earlier v1/v2 packages are untouched.

### M06 actual full-data audit, provisional membership only

Annual rows / distinct reporting dates: 2022 4,476,887 / 365; 2023 4,415,064 / 365; 2024 5,527,169 / 366; 2025 5,827,604 / 343; 2026 582,310 / 106. Total 20,829,034. Actual cutoff 2026-04-21. 30,876 full corpus invalid/missing/nonfinite price relation rows, no missing identity/date columns; no universal unit or arrivals quantity field. Streaming projected column audit `src/audit_source.py`; `reports/annual_source_audit.json`. Global duplicate/conflict counting not claimed; bounded candidate exact-key audit covers Maharashtra Wheat, chosen before validation/holdout review. Actual cohort 84,311 (82,527 2022-25), 31 districts, 412 reported market names, seven varieties, three grades, 702 exact composite keys through 2026, 249 from training period only. No exact duplicates or conflicting key/date rows in 2022-25, seven invalid rows after restricting training-period series. 50 train-eligible series under 60 weeks/75% coverage and training-only MASE scale, no alias merging. Hashed IDs represent exact source strings; not official IDs. Provisional memberships (train/validation/test): h1 1233/850/788; h2 1192/823/740; h4 1164/762/693. Diagnostic split SHA-256 `ceebe1e5d024d3851bc010ca00e02429cb12aa23993b79b4e161c0bab53996bc`. Provisional files ignored under `data/prepared/`, UNVERIFIED_SOURCE_NATIVE, no approved mapping. Weekly median of >=3 reporting days, lag one complete week, no forward-filled targets, no evaluation metrics. `prepare` rejects unverified units except explicit offline diagnostic mode. Four M06 correctness tests passed. Notebook source hash/audit preflight ran to expected STOP before candidate fit. All cells syntax compiled. M06 source data acquisition complete, not training-qualified.

Genuine unresolved blockers: mirror metadata `other`, empty LICENSE, upstream claims GODL-India; primary Kaggle page rendered no readable terms, API and DOI/DataCite inaccessible via research tool. Official AGMARKNET NIC manual section 4.2.1.1.2 describes Rs/quintal or Rs/number and local conversion; CEDA wheat view labels per quintal but not proof of exact mirror series/aggregation. No source-specific proof all cohort values retain INR/quintal. See `ml-services/price-forecasting/ATTRIBUTION_AND_LICENSE.md`. Obtain upstream license/aggregation evidence and per-series price unit confirmation, or substitute directly licensed official data with unit-labelled records and requalify. No bypass, public redistribution, cloud data upload or training authorized. `D:\workspace\krishinect-m06-qualification-v3` 45,126 bytes (12 payload files + manifest), checksums passed, code + aggregate audit only, not training-ready. All 5 complete local Parquet files remain ignored; no raw/derived records copied to this package. Prior packages remain intact.

### Exact M05 Colab workflow (owner only)

1. Local `python D:\workspace\krishinect-m05-colab-ready-v3\verify_package.py`; upload entire folder contents into `MyDrive/KrishiNect/M05/` (not extra nested folder). Keep immutable notebook under `notebooks/M05_Irrigation_EndToEnd.ipynb`; open and save editable working copy elsewhere. No requirement to install locally or reacquire data. CPU runtime, two worker threads, stable single run ID.
2. Add first setup cell in the editable copy: `from google.colab import drive; drive.mount('/content/drive')`. Next line `%pip install -r /content/drive/MyDrive/KrishiNect/M05/requirements-colab.txt`. In a new cell `!python /content/drive/MyDrive/KrishiNect/M05/verify_package.py`. Stop on any digest failure. Notebook itself mounts Drive and verifies all source/frozen hashes, numeric parity and complete split counts.
3. Run all cells with `RUN_TRAINING=False` and `RUN_FINAL_TEST=False`; expect 1118/651/537 and no training. `SOURCE_REVIEW_ACCEPTED=True` and `MEASUREMENT_SCHEMA_APPROVED=True` already set on audited release. Set RUN_TRAINING True, final false, run again to compare candidates and checkpoint to `MyDrive/KrishiNect/M05/experiments/v1/`. Review validation selection. Only after selection frozen enable RUN_FINAL_TEST=True and rerun; existing candidates restored by verified markers, final holdout runs once. Do not modify original, source or splits. After disconnect same run ID/env resumes candidates; interrupted final marker requires review; do not silently delete it. Download entire experiment folder, check final hashes, retain working notebook for reproducibility. No calibration or irrigation threshold claim unless separately validated.
4. M06 do not upload raw/provisional files or run training until actual rights/units/aggregation evidence and approved mapping are available. Local audit/preflight helpers completed. Once cleared, generate separately verified training data manifest and upload to `MyDrive/KrishiNect/M06` with immutable original and working copy, install requirements, verify source and qualified split, flags false first, train true/final false, freeze per-horizon winners, final true once. Do not relabel provisional as approved.

Actual local automated result: **7 passed in 4.06 s** (M05 three, M06 four); no failures/skips, no model fitting or heldout scoring. Package checks both passed. Next dependency: owner M05 Colab training; parallel source-evidence qualification for M06. R04/G3 open. No Git writes/push, no platform/DB or qualified ML artifact modifications.

## M06 source qualification and selection-only release - 27 December 2026 IST (latest)

This supersedes the earlier M06 source-rights/unit blocker and v3 code-only package for training and validation ONLY. Owner reports M05 Colab training underway; no changes to its notebook, source, package, artifacts or runtime. Previously acquired M06 original mirror files and full-source audit unchanged. Original Kaggle public dataset API v134 (ID 8543411, updated April 23 2026) explicitly describes min/max/modal INR per quintal and GODL-India; catalogue says Other (specified in description). Retain upstream DMI/OGD, original compiler and mirror attribution, derivative processing disclosure and no implied endorsement. Private portfolio research only; broader redistribution/commercial deployment rights remain separately reviewed. Original government timed series not independently retrieved, not ground-truth parity. AGMARKNET API returned 403, OGD portal supplied dynamic filtering page but no usable dated rows, MSAMB error, CEDA requires email/OTP and separate non-commercial attribution conditions. No need to switch sources for selection scope now; no guessed unit or assumed alternate market identity.

Actual original Kaggle v134 Parquet SHA-256: 2022 `f9c14732c462349fa66efd5f5c9ec16b084a31cc75af15c0b27d97c3d2144984`, 2023 `cd273530a70b948974ba2d2afbe149d07f71e3f4aa7bc2189edd3477feaa0fce`, 2024 `199863fd6e9c4e4838a453d20b75c0143516a23adb5749fd7d97ef57ae7d067d`. Original public metadata SHA `1e58fa50ac23f413ceea7676a709febae90b5c0e5e0e7d362030098b227ba2a9`. Compare bounded Maharashtra Wheat exact identity/date/min/max/modal, not a national rerun: 2022 22,234/22,238 exact (4 zero bounds -> null); 2023 22,578/22,581 exact (3); 2024 18,935/18,935 exact. All 63,754 match after directional normalization. Selected 50 eligible exact market/commodity/variety/grade series: 32,315/32,316 exact, one Dhule Other FAQ 2023-06-02 min zero -> null; prior filter excludes row, max/modal unchanged. No observed unit rescaling or cross-series averaging. Weekly target median of >=3 observed daily modal prices, not volume-weighted, no future target features, no official market identifier or publication vintages. Only historical regional series forecasts, not current observed prices. Details and dated matched examples in `ml-services/price-forecasting/reports/{SOURCE_QUALIFICATION_REVIEW.md,source_parity.json}`, source rights in `ATTRIBUTION_AND_LICENSE.md`.

`src/qualified_preflight.py` immutable selected-series mapping / training and validation freeze reuses prior diagnostic membership and numeric feature parity; source evidence bound to manifest. `data/prepared/qualified_selection/` contains 7 verified files; mapping SHA `250966ed103f72aaf6400c34156c3eb9d3b6551ac9a4a4ca6a0e17bb456d1f52`, features SHA `c29210bfde5a8b934256f4c1f18f40293bf36a06e17e2845f59473263b94bb58`, split SHA `057d1dae502675ed3ddb91d726eacebd57cc71e7cf531645e9fc9ed9b833453d`. Counts h1 1233/850, h2 1192/823, h4 1164/762 (train/validation). Provisional 2025 test 788/740/693, exact membership SHA `df07cd8e257ed93a145e9516c438e077d350ce97d473cd6d4048cfa3d7d0d340`; no approved holdout data, scoring or 2025/26 record upload. Six M06 regression tests passed in 3.28s (two added). Actual packaged notebook all four code cells passed with both execution flags false, missing 2025 holdout guard rejected. No local full training or final evaluation. R04/G3 remain open.

**Selection-only Colab package** `D:/workspace/krishinect-m06-selection-ready-v4`, 6,007,409 bytes, 24 verified payloads + manifest. Existing v3 and M05 packages untouched. Includes seven qualified selection files, one immutable notebook, requirements, bounded source review, public metadata, source/preflight helpers and tests. No annual Parquet, original 2025/26 or provisional target data, model binaries, credentials or runtime outputs. Local verification: `python D:/workspace/krishinect-m06-selection-ready-v4/verify_package.py`.

1. Upload package contents into `MyDrive/KrishiNect/M06/`; retain immutable original `notebooks/M06_Mandi_Price_Forecast_EndToEnd.ipynb`, use a working copy outside module root. CPU runtime. In editable Colab copy mount Drive, `%pip install -r /content/drive/MyDrive/KrishiNect/M06/requirements-colab.txt`, `!python /content/drive/MyDrive/KrishiNect/M06/verify_package.py`. Stop on integrity failure.
2. Run all notebook cells with `RUN_TRAINING=False` and `RUN_FINAL_TEST=False`. Expect exact split counts. For selection only set `RUN_TRAINING=True` and keep `RUN_FINAL_TEST=False`, rerun, preserve `experiments/v1` and frozen winner per horizon; stable environment/run identity. No final test until qualified holdout uploaded. This is not complete final-evaluation readiness.
3. Single missing input: original Kaggle v134 `parquet/2025.parquet`, expected 65,758,648 bytes. Managed egress reviewer denied transfer; no workaround. Existing mirror 2025 is already present. Exact owner PowerShell in `ml-services/price-forecasting/reports/SOURCE_QUALIFICATION_REVIEW.md` downloads only original file (no overwrite), runs `src/source_parity.py` in existing PyArrow venv, then `src/qualified_preflight.py --holdout` in existing pandas Python. If parity fails, stop. If it passes, the freeze verifies unchanged training/validation and exact predeclared holdout membership. Upload only verified `data/prepared/qualified_holdout/` under same M06 root; use same run ID, validation winner and environment, then set final flag true once. Final outputs and artifact parity to verify independently later; no test-label driven selection. Direct official comparison remains explicitly unavailable, separate deployment/source-rights review remains.

No Git writes or push performed. No changes to M01-M05, platform or database in this checkpoint. Remaining raw evidence, derived CSVs and experimental artifacts stay ignored. Next: owner M05 training result import and independent verification; parallel M06 selection, original 2025 parity and gated final evaluation. No R04/G3 acceptance until all required model evidence and integrations are complete.

## M05 v2 residual comparison checkpoint - 27 December 2026 IST

Owner-reported v1 frozen selection: persistence MAE 0.491961, RMSE 1.062006, R2 0.938734; Ridge MAE 0.628041, RMSE 1.065898, R2 0.938284; all other supervised candidates worse. Original 2024-25 holdout not evaluated. Agent independently reproduced persistence on exact 651 frozen validation rows (MAE 0.4919610855, RMSE 1.0620064844, R2 0.9387340214, bias -0.0023681516 VWC percentage points). Original v1 notebook preserved in v3 package (SHA d32a34238cc6581b0f2d74c0cde6a84d565f7752955d05b5bb6447808c479465); original data and splits checksum unchanged. Original owner-side v1 identity/selection will be verified read-only in Colab; not locally available. V2 intentionally motivated by observed v1 validation, so validation comparison exploratory, not independent proof. Updated existing consolidated notebook guarded v2 branch, no extra permanent notebook; v1 code retained but not executed. New helpers `src/residual_v2.py`, `src/prepare_residual_v2.py`, tests and `reports/RESIDUAL_V2_PROTOCOL.md`. Residual label actual subsequent VWC minus origin-day persistence, unchanged defensible features. CV only original train on three expanding folds, target years 2018/2020/2021 (no eligible 2019), 716/228, 945/75, 1019/98 fit/assessment rows. Ridge, Huber, shallow RF seven settings, only training-CV-locked challenger eligible. All predeclared gates: >=5% validation MAE gain, no RMSE increase, absolute bias within baseline +0.05 pp, neither season MAE >5% worse with >=30 samples, paired calendar block bootstrap upper <0, CV MAE beats persistence. Otherwise persistence and trained-model qualification gap. Report all family metrics and seasonal errors; no final export or holdout scoring in v2. No local model fitting.

Verified selection-only update `D:/workspace/krishinect-m05-residual-v2-update`, 368,973 bytes, 12 verified payloads + manifest. Only 1118 train and 651 validation rows; no test records in update. Seven notebook code cells executed with training disabled (four guarded v1 cells skipped); 4 new regression tests passed in 8.26 s. Upload contents ONLY to `MyDrive/KrishiNect/M05/updates/v2/`, verify package, preserve original v1 notebook/experiment, open updated notebook working copy, flags `EXPERIMENT_VERSION='v2-residual'`, `RUN_RESIDUAL_TRAINING=False` preflight then True for owner-only training. V2 outputs exclusively `experiments/v2-residual`; no holdout flags. Next owner returns v2 selection and candidate results for independent review before separate final holdout protocol. M06 selection/holdout status unchanged; R04/G3 open, all six modules and F01-F27/R00-R10 retained. No platform/database changes, Git writes or push.

## M05 v3 final persistence qualification preparation - 27 December 2026 IST

Owner reports v2 651 validation observations: persistence MAE .491961 RMSE 1.062006 R2 .938734 bias -.002368; Ridge .639478/1.058557; Huber .482967/1.066539 bias -.228049; shallow RF .614528/1.148584. CV-locked challenger shallow RF failed five of six gates; persistence retained. No retrospective Huber switch, no further tuning. Original downloaded v1 `C:/Users/Meghna/Downloads/selection (1).json` SHA-256 `78c9429b1e33fed757e46b1825b3f64703bc8fa401c57e6fe0949167c4c6aafb`, verified persistence winner and exact frozen split hash; independently reproduced all baseline metrics from selection-only validation records (MAE .4919610855107526, RMSE 1.0620064843935368, R2 .9387340214124116, bias -.002368151561443934). Original v1 and v2 update packages fully rehashed, immutable notebooks unchanged (v1 d32a34238cc6581b0f2d74c0cde6a84d565f7752955d05b5bb6447808c479465; v2 055bbb1827a208211ec69e8b30ac1005d7bf856c4d6e9c59a71b7ac3074fa19c), original feature and split bytes unchanged. Actual full downloaded v2 run not found in local Downloads/workspace/repository or inspected owner directories; v2 metrics and gate outcome remain owner-reported until original Drive artifact verification. No fabricated results. CV trial fold scores can be checked for counts, stored means and selection but independent fold-level prediction recomputation is unavailable because v2 saved validation rather than per-fold prediction rows; no retraining. New `src/final_persistence.py` verifies immutable v1/v2 selection identities, v2 10 artifact digests, candidate markers, exact seven CV settings/folds and winner, stored validation records and recomputed metrics/seasonal/bootstrap gates before any holdout parsing. Final candidate frozen to deterministic untrained persistence. The existing consolidated notebook adds guarded v3 mode; v1/v2 code present but disabled, originals remain immutable. `reports/FINAL_PERSISTENCE_PROTOCOL.md` gives details. No local heldout evaluation or model fitting.

V3 final-only update `D:/workspace/krishinect-m05-final-v3-update`, 61,973 bytes, 9 verified payloads plus manifest, no data files. Local notebook preflight passed with execution disabled (9 code cells, earlier branch cells skipped); 14 lightweight regression tests passed. Full lineage verification must pass on original Drive before any 537-row holdout scoring. Upload update only into `MyDrive/KrishiNect/M05/updates/v3-final/`, verify manifest, editable notebook copy, `EXPERIMENT_VERSION='v3-final-persistence'`, `RUN_FINAL_PERSISTENCE=False` then True once preflight confirms candidate and gates. Exclusive start marker, interrupted final run stops, completed run verifies checksums only. Output under `experiments/v3-final-persistence`: frozen selection, metrics, seasonal/yearly, residual analysis, predictions, plots, metadata/model card, JSON formula export, 12 reference predictions and checksums. Return entire v3 and v2 run folders and v1 identity/selection/split for independent final verification and subsequent standalone FastAPI artifact loading/input validation/parity tests. M05 is single-site next-day measured 50 cm VWC persistence, no trained ML qualification or irrigation prescription/farm generalization. No test metrics until owner execution. No changes M06/platform/database, no Git writes/push. R04/G3 remain open; all six mandatory modules and F01-F27/R00-R10 preserved.

## M05 standalone persistence qualification - 27 December 2026 IST

Owner Colab final archive `M05_completed_experiments.zip` found in Downloads, preserved; 1,964,711 bytes, SHA-256 `cf8b4af41632e5332a6c2169b79d133ee84dcb9949104b4c5e5070e0a87a9a70`, CRC pass. Safely imported 39 files / 2,154,781 extracted bytes into ignored `ml-services/irrigation-engine/experiments/{v1,v2-residual,v3-final-persistence}` with no overwrite. Original v1/v2/v3 notebook and requisite immutable reproducibility package inputs preserved under `experiments/reproducibility/`; external original packages and Downloads ZIP retained. V1 complete source identity (15 publisher files rehashed), 5 candidate artifacts/markers, selection and split; v2 all 10 manifest artifact SHA links, chronological 7 CV trials/folds/means, frozen CV champion, validation predictions/metrics/seasonal/bootstrap gates independently verified. Shallow RF passed only training CV MAE improvement (other five gates false), persistence retained, no Huber selection or tuning. V2 per-fold candidate raw predictions not stored; individual CV fold scores cannot be independently recreated without fitting; stored fold counts/means/selection verified. V3 all 14 completion SHA links, 5 export manifest links, start/selection/completion marks, exact 537 identity and source target/input values checked. Existing original split and feature hashes unchanged, no holdout inference repeated (recomputed metrics from saved predictions only). Actual holdout 2024-01-03 through 2025-06-29: MAE 0.3814847144614525, RMSE 0.7336265561947687, R2 0.9520850543652752, bias -0.005832945375791434 pp, exact owner parity. Monsoon n148 MAE .2987119932 RMSE .3783788651; non-monsoon n389 MAE .4129766495 RMSE .8297619621. P95 absolute error 1.338125 pp, not calibrated interval. Actual independent audit in `ml-services/irrigation-engine/src/verify_completed_m05.py` and `reports/standalone_qualification.json`.

Implemented standalone `src/service.py`, `requirements-service.txt`, `INFERENCE_CONTRACT.md`, companion `reports/MODEL_CARD.md`, updated architecture/README. Deterministic untrained persistence v3.0.0, exact formula origin-day measured VWC percent at 50 cm -> next-day VWC percent; no fitted-model runtime or datasets, validates eight independently pinned export/completion artifacts and twelve reference probes at startup. Strict finite numeric 0-100, rejects strings/booleans/nonfinite/extra fields, readiness fail closed on missing/tampered artifact, health liveness remains 200. Original imported model card/metadata/checkpoints remain untouched. Test suite `python -m pytest -q ml-services/irrigation-engine/tests`: 68 passed in 13.51 s, 0 failed/skipped (47 new service cases +21 existing), one existing Starlette TestClient deprecation warning. Actual localhost `127.0.0.1:8005` uvicorn PID 27668, 28 live checks: three GET 200, twelve reference POST 200 exact max absolute error 0, four boundary/repeat POST 200, nine invalid POST 422; actual server log status correlation confirmed, agent-owned server stopped after acceptance. No database, retraining, repeat holdout evaluation, M06 or platform changes, Git writes/push. Standalone M05 qualified within single monitored site only; trained ML qualification gap remains, no irrigation quantity/prescription, cross-site/farm generalization or calibrated uncertainty. Separate evidence-based screening and integration pending. M06 unchanged, R04/G3 remain open, F01-F27/R00-R10 and six mandatory modules preserved. Next dependency: M06 finish original 2025 parity and gated Colab completion, then independent final artifacts/standalone verification; only then dependency-ordered platform integration including M03-M06 with approved measurement scope.

## Scoped owner commits (latest reviewed groups)

Git metadata read-only. Review exact staged files and diff; no blanket staging or push.

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform'
if (git diff --cached --name-only) { throw 'Index not empty; review first' }
git add -- `
    'ml-services/yield-prediction/README.md' `
    'ml-services/yield-prediction/.gitattributes' `
    'ml-services/yield-prediction/.gitignore' `
    'ml-services/yield-prediction/ATTRIBUTION_AND_LICENSE.md' `
    'ml-services/yield-prediction/DATASET_AUDIT.md' `
    'ml-services/yield-prediction/PACKAGE_MANIFEST.json' `
    'ml-services/yield-prediction/notebooks/M04_Yield_EndToEnd.ipynb' `
    'ml-services/yield-prediction/reports/COLAB_UPLOAD_README.md' `
    'ml-services/yield-prediction/reports/MODEL_CARD.md' `
    'ml-services/yield-prediction/reports/export/feature_schema.json' `
    'ml-services/yield-prediction/reports/export/manifest.json' `
    'ml-services/yield-prediction/reports/export/model_metadata.json' `
    'ml-services/yield-prediction/reports/final_completed.json' `
    'ml-services/yield-prediction/reports/plots/feature_importance.csv' `
    'ml-services/yield-prediction/reports/plots/feature_importance.png' `
    'ml-services/yield-prediction/reports/run_identity.json' `
    'ml-services/yield-prediction/reports/selection.json' `
    'ml-services/yield-prediction/reports/test_metrics.json' `
    'ml-services/yield-prediction/reports/validation_comparison.json' `
    'ml-services/yield-prediction/requirements-colab.txt' `
    'ml-services/yield-prediction/requirements-service.txt' `
    'ml-services/yield-prediction/src/m04_data.py' `
    'ml-services/yield-prediction/src/m04_train.py' `
    'ml-services/yield-prediction/src/service.py' `
    'ml-services/yield-prediction/tests/test_m04_helpers.py' `
    'ml-services/yield-prediction/tests/test_m04_service.py' `
    'ml-services/yield-prediction/verify_completed_run.py' `
    'ml-services/yield-prediction/verify_upload.py'
if ($LASTEXITCODE -ne 0) { throw 'Staging failed' }
git diff --cached --name-only
git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'Whitespace check failed' }
git diff --cached --stat
git diff --cached
# After reviewing the exact staged diff:
git commit -m 'feat(ml): consolidate and verify M04 historical yield inference'
if ($LASTEXITCODE -ne 0) { throw 'Commit failed' }
```

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform'
if (git diff --cached --name-only) { throw 'Index not empty; review first' }
git add -- `
    'ml-services/irrigation-engine/README.md' `
    'ml-services/irrigation-engine/architecture.md' `
    'ml-services/irrigation-engine/INFERENCE_CONTRACT.md' `
    'ml-services/price-forecasting/README.md' `
    'ml-services/irrigation-engine/.gitignore' `
    'ml-services/irrigation-engine/ATTRIBUTION_AND_LICENSE.md' `
    'ml-services/irrigation-engine/notebooks/M05_Irrigation_EndToEnd.ipynb' `
    'ml-services/irrigation-engine/reports/source_audit.json' `
    'ml-services/irrigation-engine/reports/RESIDUAL_V2_PROTOCOL.md' `
    'ml-services/irrigation-engine/reports/FINAL_PERSISTENCE_PROTOCOL.md' `
    'ml-services/irrigation-engine/reports/MODEL_CARD.md' `
    'ml-services/irrigation-engine/reports/standalone_qualification.json' `
    'ml-services/irrigation-engine/requirements-colab.txt' `
    'ml-services/irrigation-engine/requirements-service.txt' `
    'ml-services/irrigation-engine/source_manifest.json' `
    'ml-services/irrigation-engine/src/moisture_data.py' `
    'ml-services/irrigation-engine/src/preflight.py' `
    'ml-services/irrigation-engine/src/residual_v2.py' `
    'ml-services/irrigation-engine/src/final_persistence.py' `
    'ml-services/irrigation-engine/src/verify_completed_m05.py' `
    'ml-services/irrigation-engine/src/service.py' `
    'ml-services/irrigation-engine/src/prepare_residual_v2.py' `
    'ml-services/irrigation-engine/tests/test_moisture_data.py' `
    'ml-services/irrigation-engine/tests/test_residual_v2.py' `
    'ml-services/irrigation-engine/tests/test_final_persistence.py' `
    'ml-services/irrigation-engine/tests/test_m05_service.py' `
    'ml-services/irrigation-engine/verify_package.py' `
    'ml-services/price-forecasting/.gitignore' `
    'ml-services/price-forecasting/ATTRIBUTION_AND_LICENSE.md' `
    'ml-services/price-forecasting/notebooks/M06_Mandi_Price_Forecast_EndToEnd.ipynb' `
    'ml-services/price-forecasting/reports/annual_source_audit.json' `
    'ml-services/price-forecasting/reports/provisional_preflight.json' `
    'ml-services/price-forecasting/reports/SOURCE_QUALIFICATION_REVIEW.md' `
    'ml-services/price-forecasting/reports/source_parity.json' `
    'ml-services/price-forecasting/requirements-colab.txt' `
    'ml-services/price-forecasting/source_manifest.json' `
    'ml-services/price-forecasting/src/audit_source.py' `
    'ml-services/price-forecasting/src/diagnostic_preflight.py' `
    'ml-services/price-forecasting/src/forecast_data.py' `
    'ml-services/price-forecasting/src/qualified_preflight.py' `
    'ml-services/price-forecasting/src/source_parity.py' `
    'ml-services/price-forecasting/tests/test_forecast_data.py' `
    'ml-services/price-forecasting/verify_package.py'
if ($LASTEXITCODE -ne 0) { throw 'Staging failed' }
git diff --cached --name-only
git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'Whitespace check failed' }
git diff --cached --stat
git diff --cached
# After reviewing the exact staged diff:
git commit -m 'feat(ml): qualify M05 and freeze source-compared M06 selection cohort'
if ($LASTEXITCODE -ne 0) { throw 'Commit failed' }
```

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform'
if (git diff --cached --name-only) { throw 'Index not empty; review first' }
git add -- `
    'docs/engineering/DEVELOPMENT_HANDOFF.md' `
    'docs/engineering/EXECUTION_PLAN.md' `
    'docs/engineering/IMPLEMENTATION_LOG.md' `
    'docs/engineering/R04_M03_CONTINUATION_HANDOFF.md' `
    'docs/engineering/R04_M04_M06_CONTINUATION_HANDOFF.md'
if ($LASTEXITCODE -ne 0) { throw 'Staging failed' }
git diff --cached --name-only
git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'Whitespace check failed' }
git diff --cached --stat
git diff --cached
# After reviewing the exact staged diff:
git commit -m 'docs(engineering): record R04 source qualification and Colab handoff'
if ($LASTEXITCODE -ne 0) { throw 'Commit failed' }
```

```powershell
git status --short --untracked-files=all
git log -4 --oneline
```

## Current platform checkpoint — 28 December 2026 IST

M04/M05 standalone qualifications retained; M04 new support-selector read-only endpoint tested, standalone 9 passed and actual local socket acceptance as documented in OVERNIGHT_EXECUTION_REPORT.md. M05 persistence service unchanged, actual fresh socket probes match exactly; no trained-model or irrigation prescription claim. Farmer-only platform APIs and field-linked UI for M03–M05 implemented; current backend security 161 passed, 2 managed-Windows skips; TypeScript passed. Actual DB and browser acceptance pending. M06 v1 selection reconciliation and immutable v2 expansion workflow completed to real qualification execution blocker; see `ml-services/price-forecasting/reports/V2_CHECKPOINT.md` and `README_V2.md` for precise commands. No expanded source stats/package claimed; original 2025 file remains missing. Do not retrain or re-evaluate M03–M05. R04/G3 incomplete; all six mandatory modules unchanged in scope.

### 28 December 2026 — M06 source reconciliation and independent implementation

Fresh streaming audit verified 20,829,034 source records, all five pinned annual files, 2026-04-21 cutoff; bounded 84,311 records, 702 series, zero duplicate excess/conflicting series-day groups. Frozen 50 V1 series and 1,233/850, 1,192/823, 1,164/762 train/validation memberships independently reconstructed. The actual 2025 HF mirror is 71,858,358 bytes, SHA-256 65a848dfc4be3f84a911e5375abfa5d67481cf547c6a9ae382932d9166bb5e93. Separate original Kaggle v134 parquet/2025.parquet (65,758,648 bytes, no published hash) still absent; no local credential indicators. Expanded V2 qualification specifically rejected by managed review for unsolicited unknown Visual Studio telemetry; no bypass, no real V2 fit/holdout. Standalone historical-only service (50 series, 6,563 weekly points through 2024-12-29) and farmer-only gateway/UI/config implemented, actual history HTTP success and forecast readiness/predict 503 confirmed. 32 M06 tests passed with one Starlette warning, 23 gateway tests warning-strict passed, 6 frontend targeted tests passed; TypeScript/scoped lint pass. New one-shot evaluator infrastructure exists; actual selected model export and outcome unverified. No database tests repeated. M06/R04/G3 not accepted. Next: owner acquire exact Kaggle v134 original, run trusted local V2 preflight/package then Colab selection and separately qualify/freeze 2025 before one-shot evaluation. See ml-services/price-forecasting/reports/M06_COMPLETION_CHECKPOINT.md. No change to M01–M05 artifacts or F01–F27/R00–R10 scope.

### 28 December 2026 — M06 original 2025 acquired; reconciliation boundary

Owner acquired exact Kaggle v134 parquet/2025.parquet. Independent filesystem verification matched 65,758,648 bytes and SHA-256 6a5f576d9ffad08bfee6f541bcde6c8d6f7f0df366b124a223bcf49abed37374; PyArrow metadata 5,819,482 rows/6 row groups, all 11 fields. Mirror 5,827,604 rows/47 row groups; net 8,122. Original date metadata ends 2025-12-30 and mirror 12-31. New month-partition record-multiset comparison actually completed January–February: 1,159,463 rows on each side, 1,158,403 exact, 1,060 directional zero-min/max-to-null pairs, zero residual. Managed reviewer rejected further comparison because of unsolicited dc.services.visualstudio.com telemetry with unknown payload. No bypass, full national report absent, remaining 8,122 discrepancy not proven to be Dec 31 alone. The separate expanded 2022–24 preflight remains blocked by prior same telemetry refusal; no expanded manifest or package. New synthetic reconciliation regressions, original SHA pin for post-selection holdout qualification and documented evidence. No 2025 training input or forecast scoring. Official DMI pricing standard/GODL attribution reconfirmed; private historical research only, actual selected-series parity and deployment rights remain pending. Owner action: run updated README_V2.md local block (national source comparison, expanded selection preflight, test and package generation); original need not be downloaded again. Full procedure/evidence in ml-services/price-forecasting/reports/2025_SOURCE_RECONCILIATION_CHECKPOINT.md. M06/R04/G3 not accepted.

Final current M06 regression suite after source-reconciliation tests and exact original SHA gate: 36 passed in 7.62s, zero failures/skips, one existing Starlette TestClient deprecation warning. Neither raw source changed, no national COMPLETE report/expanded manifest/Colab package/holdout manifest produced, no Git staging, commit or push.

### 28 December 2026 — M06 national residuals and approved wheat source parity

Owner completed full 12-month national source multiset audit. National report SHA 35b46dba9c4bd1c6809482747403954ed9e2de2b875505c44f3eff0bec373edd. Independently reproduced December exact records and the fixed approved cohort; detailed report SHA 24de643f6b5a57ab3e9e80c8dbf66f53cfd817a3206c4b24f955140a69e99ded. 5,811,080 exact, 5,315 directional zero-bound-to-null pairs, 3,087 original residual vs 11,209 mirror residual. Net 8,122 = 5,297 Dec 30 and 5,910 Dec 31 mirror-only key-days, minus 3,081 original duplicate copies (3,080 Dec 28 and one Dec 29), two original-only invalid-bound records Dec 15/16 and two net source-conflict collapses Dec 28. Two same-key changes exactly match componentwise means of conflicting originals; Chhpara maize modal 1730 is neither original modal (1750/1710), so no assumed source correction or normalization. Direct primary-vintage reasoning remains unavailable. All Maharashtra wheat: 18,730 exact; one excess original duplicate and 43 additional mirror key-days. Fixed approved 50-series scope: 8,177/8,177 exact, zero residual/duplicates, no normalization. National equivalence false; no final holdout scoring or expanded V2 source parity. 2022–24 preprocessing is methodologically independent, no 2025 audit feedback or change in frozen selection policy; previous managed refusal for actual expanded_data.py due unsolicited telemetry remains, not retried/bypassed. Owner only needs README_V2.md current first block, no more downloads or national scan. Full detailed 2025 report excluded from Colab selection payload. Current M06 suite 38 passed in 6.55s, one known Starlette warning, none failed/skipped. No raw file edits, Git writes, database work, model training or holdout evaluation; R04/G3 open.


## 28 December 2026 — M06 V2.1 final research disposition (supersedes earlier pending status)

Owner completed Q1/Q2/Q3 source qualification and one-shot 2025 evaluation. Agent independently verified all eight final payloads, frozen holdout identity (11,261 observations), and recomputed six metrics per horizon from stored predictions without inference. Last-observed selected at 7/14/28 days; MAE 60.502836/74.366288/95.614732, RMSE 105.036506/125.447526/157.519190, MASE 1.417617/1.791212/2.425233. All horizons fail MASE <= 1; 0 qualified, no snapshot, forecasting remains unavailable. Original sources and V2.1 workspaces preserved; exact frozen evidence copied and checksum-verified in ignored module experiments/v2.1-research-archive (210 files). Repository V2.1 rolling-std correction and 8 regression tests imported (8 passed); actual-artifact in-process history/readiness/forecast-unavailable checks passed, one existing Starlette warning. No training, repeat scoring, live browser/database verification, Git write or push. Historical-only research is not current-price or qualified forecast deployment. See ml-services/price-forecasting/reports/M06_V21_FINAL_QUALIFICATION.md for exact metrics, hashes, evidence and next task. Do not repeat 2025 evaluation. R04/G3 remain open; F01-F27 and R00-R10 and all six ML modules remain mandatory. Next: owner consolidated historical/unavailable browser acceptance; future V3 only with independently approved new evaluation period/methodology.
