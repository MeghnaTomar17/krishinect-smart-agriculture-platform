# Experiment artifacts

CNN-V1 is prepared but not yet run. Execute `notebooks/03_custom_cnn_baseline.ipynb` in the module `.venv`; full training is owner-run. Each execution writes to a unique `experiments/cnn_v1/runs/<run-id>/` folder and never overwrites earlier runs.

## Local CPU

Use the installed module Python 3.12 environment and select **Python 3.12 (KrishiNect Disease Detection)**. CNN-V1 uses CPU unless the active PyTorch build reports an available CUDA GPU. Local Intel Arc is not targeted. A short disposable benchmark estimates runtime before the training cell. Set `SMOKE_TEST_ONLY=True` for a diagnostic run that does not produce performance metrics or a review bundle.

## Cloud CUDA

Use an isolated cloud environment with an official CUDA-compatible PyTorch/Torchvision build. Set `KRISHINECT_DATA_ROOT` to the workspace containing the existing `data/metadata/` and `data/raw/` layout. The notebook verifies saved manifest checksums and class mapping. It does not download or upload data.

## Resume

Set `RESUME_FROM` in the notebook configuration cell to the previous run's `last_checkpoint.pth`, then run the notebook. Checkpoint, optimizer, early-stopping and random generator states are restored; a fresh run folder is created.

## Outputs

Per-run artifacts include experiment/environment/model configuration, CSV/JSON training history, validation-only metrics and predictions, confusion matrices, error analysis, plots, and `best_model.pth` / `last_checkpoint.pth`. The root review ZIP contains lightweight review files and plots but excludes datasets, environments, and model checkpoints. The frozen test split is never evaluated by CNN-V1. Preserve PlantVillage CC BY-SA 3.0 attribution and applicable share-alike conditions.
