# Plant Disease Detection

## Objective

Explore and validate candidate plant leaf image datasets for disease classification. This is an independent research workspace, not connected to the KrishiNect backend or frontend.

## Development status

**Stages 3A-4 complete. Owner completed the consolidated Colab continuation; CNN-V1 selected at epoch 18 after 20 completed epochs.** The frozen Stage 4 split contains 52,448 eligible images; 1,836 unresolved review images and 21 redundant exact-duplicate copies remain excluded. Saved held-out accuracy 98.5369%, macro-F1 98.1144%; locally recomputed from saved predictions without rerunning held-out inference. See [model card](reports/M03_MODEL_CARD.md) and [standalone inference contract](reports/M03_INFERENCE_CONTRACT.md). Not field-validated or integrated into the platform.

## Workspace

```text
data/raw/        Local source datasets (ignored by Git)
data/processed/  Derived datasets (ignored by Git)
data/metadata/   Lightweight registry and attribution metadata
notebooks/       Reproducible image data exploration
src/             Reusable audit code
artifacts/       Model and other large artifacts (ignored by Git)
experiments/     Local experiment outputs (ignored by Git)
reports/         Provenance and audit reports
tests/           Focused audit utility checks
```

## Dataset and license

The audit uses PlantVillage `raw/color` at pinned commit `7f7ecc7e1eaca78107e3affe7cb5abd9427e139a`. The snapshot currently contains 54,305 images in 38 class folders. The original release states CC BY-SA 3.0 and says algorithms trained on the data fall under the same license. The owner has authorized academic/portfolio research, résumé demonstrations, and limited invited-user testing, with no current commercial plans. Attribution and share-alike terms must be preserved where applicable. Training remains pending owner review of the Stage 3D results and unresolved candidate groups; resolve remaining licensing boundaries before public model distribution. Details are in `data/metadata/dataset_registry.json`, `data/metadata/plantvillage_attribution.md`, and `reports/dataset_provenance.md`.

## Reproducing Stage 4 preprocessing

Use the module-specific Python 3.12 environment. CPU-only PyTorch 2.14.1 and Torchvision 0.29.1 were installed from the official PyTorch CPU wheel index. Example PowerShell install command: `python -m pip install torch==2.14.1 torchvision==0.29.1 --index-url https://download.pytorch.org/whl/cpu`. Use 64-bit Python 3.12 in the module `.venv`; the notebook requires `torch`, `torchvision`, `ipykernel`, `jupyterlab`, `numpy`, `pandas`, `Pillow`, and `matplotlib` (all specified by `requirements.in` / `requirements.txt`). In PowerShell, from this module directory, register the existing environment once with `python -m ipykernel install --user --name krishinect-disease --display-name "Python 3.12 (KrishiNect Disease Detection)"`, then open `notebooks/02_dataset_preprocessing.ipynb` in JupyterLab and select that kernel. Run all cells from top to bottom. The first cell generates the split manifest and training-only statistics; later cells create validation results, figures, JSON summaries, and the Markdown report. The split manifest is generated locally and ignored by Git. Share the executed `.ipynb`, `reports/plantvillage_notebook_execution_artifact.json`, `reports/plantvillage_preprocessing_summary.json`, `reports/plantvillage_preprocessing_report.md`, `reports/plantvillage_split_manifest_checksums.json`, and `reports/plantvillage_preprocessing_figures/` for review.

## CNN-V1 custom CNN experiment

The from-scratch CNN-V1 architecture and training/evaluation routines are in `src/cnn_v1.py`. The owner-run notebook is `notebooks/03_custom_cnn_baseline.ipynb`; it verifies the existing Stage 4 manifests/checksums, constructs train/validation loaders only, and reserves the frozen test set. Defaults are seed 42, 20 epochs, batch 32, Adam 0.001, unweighted cross-entropy, dropout 0.3 and validation macro-F1 early stopping. It creates a unique run folder under `experiments/cnn_v1/runs/`, saves resumable checkpoints, and writes a lightweight review bundle at `experiments/cnn_v1/cnn_v1_review_bundle.zip` (timestamped name if that file already exists). No full training has been executed. See `experiments/README.md` for CPU, cloud GPU and resume guidance.

Use the module Python 3.12 `.venv` kernel. On Windows, start JupyterLab from this module directory and select **Python 3.12 (KrishiNect Disease Detection)**. For a mounted cloud copy, set `KRISHINECT_DATA_ROOT` to the workspace root containing `data/metadata` and `data/raw`; do not download/upload the data automatically. A CUDA environment must provide an official CUDA-compatible PyTorch build.

## Reproducing the audit

On Windows PowerShell, activate the module environment and run:

```powershell
.\.venv\Scripts\Activate.ps1
python -m unittest discover -s tests -v
python scripts/build_plantvillage_notebook.py
jupyter nbconvert --to notebook --execute --inplace notebooks/01_plantvillage_data_exploration.ipynb
```

The notebook writes Stage 3C audit tables, figures, JSON, and a Markdown report under `reports/`. After the notebook run, execute `python scripts/build_plantvillage_training_readiness.py` to verify current SHA-256 values against the Stage 3C inventory and generate the Stage 3D manifests, candidate contact sheets, and readiness report. It does not preprocess, split, augment, rebalance, relabel, or train.

## Framework and limits

CNN-V1 is the first custom architecture prepared for owner-run training; no model has been trained yet. Controlled research-station images do not represent field variability, and images of the same leaf may create leakage across random image splits. Audit findings are not diagnoses or agronomic advice. See `reports/plantvillage_dataset_audit.md` after notebook execution.
