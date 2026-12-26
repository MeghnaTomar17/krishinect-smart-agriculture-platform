# Plant Disease Detection — Research Workspace

## Scope and status

Module 03 is an independent image-classification research workspace. Stages 3A–3C established the environment, provenance, original-color snapshot, and image audit. Stage 3D prepared duplicate-review and training-readiness manifests. Stage 4 implementation installs module-local CPU PyTorch and provides deterministic leakage-aware split manifests, class mappings, train-only normalization statistics, and lazy DataLoaders. The owner executed the Stage 4 preprocessing notebook; the frozen split/configuration and review artifacts are saved. CNN-V1 implementation and notebook are prepared but the owner has not run training.

## Data

PlantVillage is pinned to author repository commit `7f7ecc7e1eaca78107e3affe7cb5abd9427e139a`, `raw/color` only. Its 54,305 local images are excluded from Git. The source states CC BY-SA 3.0 and an algorithm share-alike condition; attribution and applicable terms are recorded in the module. Owner-authorized use is academic and portfolio work, including limited invited-user testing; there are no current commercial plans. Any public model distribution requires review of the applicable licensing boundary.

Candidate research records PlantDoc as a deferred field-image candidate with unresolved underlying photo rights, ICAR Rice & Maize as deferred pending license/provenance details, and Kaggle Cassava as deferred pending terms for use outside its competition. See `reports/dataset_provenance.md` and `data/metadata/dataset_registry.json`. Stage 3D results and limitations are in `reports/plantvillage_training_readiness.md`.

## CNN-V1 baseline

PyTorch 2.14.1+cpu and Torchvision 0.29.1+cpu are installed in the module virtual environment. CNN-V1 is a four-block custom CNN implemented in `src/cnn_v1.py`; `notebooks/03_custom_cnn_baseline.ipynb` contains its owner-run training/evaluation workflow. The full experiment remains unexecuted.

## Boundaries

Raw images, processed data, checkpoints, and experiments stay outside Git. Raw data remains preserved. CNN-V1 uses the frozen Stage 4 splits, with no augmentation, weighted sampling, or class-weighted loss. Frozen test data remains reserved and must not be evaluated in CNN-V1. Controlled PlantVillage images have a field-domain gap, and multiple views of the same leaf present a split-leakage risk. Any backend integration requires separate design and approval.
