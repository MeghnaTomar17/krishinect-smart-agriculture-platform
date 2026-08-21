# Crop Recommendation Production Audit

Audit date: 2026-08-21. Scope: `ml-services/crop-recommendation`, crop-recommendation backend adapter, React integration, and associated documentation. The frozen artifact and raw dataset were inspected but not regenerated or modified.

## Overall assessment

**READY WITH MINOR ISSUES.** The serving boundary, artifact integrity controls, input/response contracts, and error translation are implemented and tested. The remaining items are reproducibility and local developer-tooling concerns, not blockers for the current local architecture.

## Findings

| Severity | Finding | Evidence / disposition |
|---|---|---|
| CRITICAL | None | No blocker found in artifact loading, prediction contract, or cross-layer routing. |
| HIGH | None | Backend does not load model code/artifacts and service does not retrain or read the raw dataset at runtime. |
| MEDIUM | Runtime environment is not lockfile-pinned | `pyproject.toml` uses lower-bound dependencies. Packaging metadata records model parameters and dataset provenance, but not exact package versions. Pinning/locking is recommended before an external deployment. |
| LOW | Frontend lint command is unavailable | `npm run lint` references ESLint, but ESLint is not installed in the existing frontend manifest. Build/type-check succeeds; no toolchain was added for this audit. |
| LOW | The complete backend suite has an unrelated asyncpg/event-loop failure | The dedicated crop integration suite passes. The pre-existing failure occurs in auth/database tests and is outside this module. |
| INFORMATIONAL | Dataset generalization is constrained | The 2,200-row source is perfectly balanced and highly structured; locked-test performance is a benchmark result, not evidence of field generalization. |
| INFORMATIONAL | Local browser verification is environment-limited | The local services were reachable, but the browser automation policy blocked localhost UI navigation. No browser success was claimed. |

## ML and artifact audit

- Raw CSV SHA-256 is `54A5A6E5408668E668667EFC50DE2FC867C1B875E0431B4F54DD331B0A109A4E`.
- `validate_artifact` checks the committed `model.joblib`, `metadata.json`, and `manifest.json` hashes, schema, class mapping, estimator type, and frozen hyperparameters.
- Metadata records 1,870 development-training rows, 330 locked-test rows, seed 42, seven original unscaled features, model version `1.0.0`, and locked-test metrics.
- Reproduction inputs are documented: the raw-dataset hash, deterministic 70/15/15 stratified split seed (`42`), feature ordering, algorithm parameters, and final development-data definition. Exact package-version locking is the outstanding reproducibility improvement.

## Contract audit

The exact request fields are consistent from preprocessing through artifact metadata, ML Pydantic schema, backend Pydantic schema/client, and frontend TypeScript type:

```text
N, P, K, temperature, humidity, ph, rainfall
```

All server boundaries reject missing/extra fields, strings, NaN, and infinity. Mapping inputs are reordered by artifact metadata before model inference. The response contract is likewise consistent: `crop`, `confidence`, `top_predictions`, `model_version`.

## Service and security audit

- ML startup validates and loads one artifact into memory; prediction does not retrain, read data, or invoke notebooks.
- Readiness is 503 unless a model and metadata were loaded successfully.
- ML errors are controlled 500/503 responses without filesystem paths, traces, or model internals.
- Backend uses one HTTP request with an explicit 3-second timeout; timeout/unavailability maps to 503 and malformed/upstream failure maps to 502.
- The backend crop adapter contains no sklearn, joblib, artifact, dataset, notebook, shell, or database dependency.
- Frontend calls only `/api/v1/crop-recommendation` through its existing API client, with no model or ML-service URL leakage.
- No committed secrets or user-controlled artifact path/API loading route was identified in the scoped code. `CROP_MODEL_ARTIFACT_DIR` is a process environment setting, not request input.

## Dependency audit

The backend already declares and uses `httpx`. The ML project explicitly declares FastAPI, Uvicorn, joblib, NumPy, pandas, and scikit-learn; research/notebook dependencies remain in the same project manifest. No missing direct production import was found. The intentionally limited audit made no bulk upgrades.

## Code changes in this audit

| Problem | Why it matters | Change | Reasoning |
|---|---|---|---|
| ML README was obsolete and stated that packaging, inference, and integration did not exist | It could lead developers to follow an incorrect operating model | Updated `README.md` with actual serving architecture, endpoints, artifact behavior, local run command, and limitation | Documentation-only correction; the artifact and runtime code remain unchanged |
