# M04 Crop Yield — private Colab execution package

Read ATTRIBUTION_AND_LICENSE.md and DATASET_AUDIT.md before proceeding. **Owner-reviewed private, non-commercial research intent recorded. Do not upload dataset files or start training until the potential DES reproduction-permission restriction and unavailable IDP copyright/download conditions are clarified as documented in ATTRIBUTION_AND_LICENSE.md.** This folder is a self-contained copy in an isolated workspace; no worktree, Git operation, platform branch, database or application integration is required.

## 1. Verify before upload

In PowerShell:
```powershell
$M04 = 'D:\workspace\krishinect-m04-upload'
python "$M04\verify_upload.py"
Get-FileHash -Algorithm SHA256 -LiteralPath "$M04\PACKAGE_MANIFEST.json"
```

Compare the manifest hash to the handoff. Original ZIP is included; the extracted CSV is not duplicated. All prepared files already exist and must remain immutable. The notebook re-derives and compares membership and values without overwriting them.

## 2. Private Drive and Colab (only after source clearance)

1. Create private Google Drive folder MyDrive/KrishiNect/M04. Upload the **contents** of this package there, maintaining the folder hierarchy. Do not share the folder or publish notebook/data.
2. Open notebooks/M04_Yield_EndToEnd.ipynb with Google Colab. Use File > Save a copy in Drive to create a working notebook outside the immutable M04 directory. Edit flags in that copy only.
3. Runtime > Change runtime type: CPU is supported, GPU (e.g. T4) optional for XGBoost/CatBoost. CPU candidates remain CPU; default THREADS=2. Mount Drive and install requirements in a temporary setup cell:
```python
from google.colab import drive
drive.mount('/content/drive')
%pip install -r /content/drive/MyDrive/KrishiNect/M04/requirements-colab.txt
```
4. Restart runtime if prompted. Run all notebook cells with SOURCE_REVIEW_ACCEPTED=False, RUN_TRAINING=False, RUN_FINAL_TEST=False. The exact package and raw ZIP/CSV hashes, frozen files, reconstruction and split identities must pass. Expected 147,991 clean and 116,628 supported; train 82,589, validation 17,277, test 16,762 supported. No candidate fits or test inference.
5. After preflight and documented owner clearance, set SOURCE_REVIEW_ACCEPTED=True, RUN_TRAINING=True, RUN_FINAL_TEST=False; keep default RUN_ID and candidate list unless deliberately starting a new run. Run all. Review validation_comparison.json and immutable selection.json. Do not choose using test scores.
6. After selection review, set RUN_FINAL_TEST=True without changing the run ID, environment or configuration. Run all. Existing completed candidates are verified/reused; final evaluation requires the frozen winner. Do not use test results to retune a candidate or choose a new winner.
7. On disconnection: reconnect, use the same execution copy, mount Drive, install matching packages if necessary, use identical runtime type/device, versions and flags. Only incomplete candidate work restarts. If GPU or a dependency is not available, report the error; use a new approved run ID/configuration before evaluation rather than manipulating markers. Run one session per run. Version identity is persisted; dependencies specify compatible ranges, not an exact Colab lock.
8. Runtime planning estimate, not measured: 5–30 minutes for compact candidates, 4–8 GB free RAM; CPU/GPU availability and speed may differ. No large search.

## 3. Download and verify

Download the entire MyDrive/KrishiNect/M04/runs/des_1997_2023_v1 folder after final_completed.json exists. Keep it intact, outside the package and Git repository. For example:
```powershell
$M04 = 'D:\workspace\krishinect-m04-upload'
$Run = 'D:\workspace\m04-results\des_1997_2023_v1'
python "$M04\verify_upload.py" --run "$Run"
```
Copy ATTRIBUTION_AND_LICENSE.md and owner clearance into the downloaded handoff separately. Expected artifacts: run identity, candidate completion records/models, validation comparison, selection, held-out test metrics/predictions/grouped errors, support coverage, plots, model card, export joblib/metadata/schema/manifest, completion marker. Never deserialize untrusted joblib. Do not commit raw/processed data, outputs, checkpoints or credentials.

Historical-only data and inference scope: agricultural years 1997–98 to 2022–23, 12 qualified crops, supported district/crop/season series. Training lags are strictly earlier crop-year observations; holdouts use frozen history through 2016. Exact publication timing is unverified; no real-time or future/individual-farm forecast. Actual model performance pending owner execution.
