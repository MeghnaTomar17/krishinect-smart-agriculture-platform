# Production model packaging

## Why Model Packaging Matters

Packaging makes the finalized model independently loadable by serving code. It separates reproducible experimentation from runtime inference: production loading reads an artifact only and never reads the raw dataset, runs a notebook, downloads data, or tunes a model.

## Artifact Structure

`artifacts/crop-recommendation/` contains `model.joblib`, `metadata.json`, and `manifest.json`. The model is the exact frozen Extra Trees estimator reconstructed on 1,870 development observations. Metadata describes the serving contract and the manifest protects the model and metadata with SHA-256 hashes.

## Model Serialization

Joblib serializes the sklearn estimator. `load_model_artifact` validates the artifact before loading it, and `CropPredictor` provides validated `predict` and `predict_proba` methods.

## Metadata and Dataset Provenance

Metadata records model version `1.0.0`, algorithm, actual feature ordering, actual fitted class order and mapping, hyperparameters extracted from the estimator, training/test boundaries, locked-test metrics, random state, and source dataset SHA-256. It records 1,870 development-training rows and 330 locked-test rows—not 2,200 training rows.

## Integrity Verification

The manifest stores separate SHA-256 digests for `model.joblib` and `metadata.json`. Validation checks file existence, JSON validity, digests, feature schema, class mapping, algorithm, and persisted hyperparameters. Any mismatch raises a useful validation error instead of allowing a potentially altered model to serve.

## Versioning

The initial artifact is `1.0.0` using `MAJOR.MINOR.PATCH`: a model architecture or interface-contract change increments MAJOR; a retrained model with the compatible interface increments MINOR; a metadata or packaging correction increments PATCH.

## Inference Contract

Inference requires exactly these named, ordered features: `N`, `P`, `K`, `temperature`, `humidity`, `ph`, and `rainfall`. The interface accepts a named mapping or a pandas DataFrame with that exact order, validates numeric finite values, and rejects missing/extra keys, strings, NaN, and infinity. It does not clip values or invent agricultural thresholds.

## Failure Modes

Missing artifact files, malformed metadata, changed files, schema drift, class drift, parameter drift, and invalid request inputs fail clearly. A package/environment mismatch may also prevent joblib from loading an estimator; dependency versions should be managed when deployment is introduced.

## Production Loading

`CropPredictor.from_artifact()` performs integrity validation, loads the estimator and metadata, and serves local predictions. It does not retrain or touch the training dataset. No HTTP, FastAPI, backend, or frontend integration is included in this stage.

## Limitations

This artifact is a local sklearn/joblib deliverable, not yet an API or container. Probabilities are model scores, not farmer-facing agronomic advice; SHAP values are intentionally not exposed. Future retraining needs fresh evaluation and a new artifact version.
