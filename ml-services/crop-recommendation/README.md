# Crop Recommendation ML Service

## Current status

This is the production-oriented Crop Recommendation ML service for KrishiNect. It serves a validated, versioned `ExtraTreesClassifier` artifact through FastAPI and remains separate from the KrishiNect backend.

The service accepts seven numeric field-condition inputs—`N`, `P`, `K`, `temperature`, `humidity`, `ph`, and `rainfall`—and returns a predicted crop, its model probability, three ranked predictions, and model version. It does not provide agricultural guarantees or advice.

## Architecture

```text
React frontend → KrishiNect backend → this ML service → packaged model artifact
```

The backend communicates with this service over HTTP. It does not import sklearn/joblib, load model artifacts, or reproduce inference logic.

## Artifact and contract

The committed artifact is in `artifacts/crop-recommendation/`:

```text
model.joblib
metadata.json
manifest.json
```

The manifest uses SHA-256 integrity checks. The service validates the artifact before loading it once at startup; it never retrains, reads the raw CSV, or executes notebooks on the request path.

## Local run

From this directory, install the project dependencies and run:

```bash
uvicorn crop_recommendation.api.app:app --reload --port 8001
```

Endpoints:

- `GET /health` — process liveness
- `GET /health/ready` — validated artifact readiness
- `POST /predict` — crop prediction
- `/docs` — OpenAPI documentation

Set `CROP_MODEL_ARTIFACT_DIR` only when an alternate artifact directory is intentionally required. The default is project-relative and contains no machine-specific path.

## Repository layout

```text
notebooks/   Reproducible research and demonstrations; never used by serving
src/         Reusable production package and FastAPI service
tests/       Artifact, inference, and contract tests
scripts/     Reproducible packaging helper
artifacts/   Versioned production model, metadata, and manifest
research/    Experiment, evaluation, explainability, and packaging records
```

## Model limitations

The model was evaluated on a small, perfectly balanced, highly structured benchmark dataset (2,200 rows, 22 classes). Its locked-test Macro F1 of `0.996966` must **not** be interpreted as real-world agricultural accuracy or guaranteed crop suitability. Inputs and outputs are model semantics, not agronomic advice.

See the research and integration documents for evaluation, explainability, packaging, inference, and backend/frontend details.
