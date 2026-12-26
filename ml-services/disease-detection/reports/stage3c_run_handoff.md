# Stage 3C notebook run handoff

The audit notebook is ready to run, but has not completed execution in this environment. The local full scan was stopped at the user's direction so it can be run in their notebook session and returned for review. Raw PlantVillage images remain read-only. The setup cell now locates the module when Jupyter starts in either the repository root or the module directory.

## Run

From `ml-services/disease-detection`, activate the module's `.venv`, then open `notebooks/01_plantvillage_data_exploration.ipynb` in Jupyter and select the `Python 3 (disease-detection)` kernel. Run all cells. The environment is pinned in `requirements.txt`. The scan hashes and decodes all 54,305 local images and may take several minutes.

Alternatively, in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=7200 notebooks/01_plantvillage_data_exploration.ipynb
```

## Return for review

Please provide the executed `01_plantvillage_data_exploration.ipynb` (with cell outputs) and `reports/plantvillage_dataset_audit.md`. If convenient, include `reports/plantvillage_audit_summary.json` and `reports/plantvillage_class_distribution.csv`. These compact artifacts carry execution status and the key results.

The run also writes figures under `reports/plantvillage_figures/`, compact class/crop/quality tables under `reports/`, an unexpected-entry listing, and a full per-image inventory plus duplicate details under `data/metadata/`. Detailed per-image and per-pair files are Git-ignored due to their size; they need not be attached unless a specific finding requires investigation.

The notebook does not preprocess, split, augment, rebalance, delete, train, or modify raw images. Training approval remains pending review of the completed audit.
