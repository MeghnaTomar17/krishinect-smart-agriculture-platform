# FastAPI inference service

## Service Architecture

The standalone ASGI application follows `HTTP route → Pydantic schema → CropRecommendationService → validated packaged model`. `create_app` creates one service instance and its lifespan loads the verified artifact once at startup. Prediction routes never retrain, read the raw CSV, execute notebooks, or run SHAP.

## Request Contract

`POST /predict` requires exactly seven finite numeric fields: `N`, `P`, `K`, `temperature`, `humidity`, `ph`, and `rainfall`. Extra or missing fields, strings, NaN, and positive/negative infinity return HTTP 422. Feature order is built from artifact metadata, not JSON arrival order.

## Response Contract

Successful responses include the selected `crop`, its model probability as `confidence`, three descending `top_predictions`, and `model_version`. Crop names and the version come from the validated artifact metadata. No SHAP values or agricultural advice are returned.

## Model Loading

The service obtains its artifact location from `CROP_MODEL_ARTIFACT_DIR`, defaulting to the project-relative `artifacts/crop-recommendation`. Startup calls the existing model/manifest validator before making the estimator available in memory. A failed load leaves the process alive for liveness diagnostics but returns HTTP 503 for readiness and predictions.

## Health vs Readiness

`GET /health` reports only process liveness (`{"status":"ok"}`). `GET /health/ready` reports readiness only when the model, metadata, and artifact validation are available; it returns the artifact model version.

## Error Handling

Schema failures are controlled 422 responses. A not-ready artifact produces 503 without filesystem or stack-trace details. Unexpected prediction failures are logged internally and return a generic 500 response. Logs include startup, validation/load outcomes, and failures, but do not log full request payloads by default.

## Artifact Independence

Inference uses only `model.joblib`, `metadata.json`, and `manifest.json`. Tests verify service startup succeeds while raw-CSV access is prohibited. The code contains no training call in app creation, startup, or prediction.

## Latency Baseline

On this local machine, after warm-up, 100 sequential in-memory predictions measured mean **117.205 ms**, median **116.099 ms**, and p95 **122.515 ms**. This is a local single-process baseline, not a distributed-load benchmark.

## Testing Strategy

API tests cover liveness, readiness, valid response schema, top-three ordering, deterministic repeated prediction, missing/extra fields, strings, NaN, and infinity. Service tests verify artifact-only startup and deterministic prediction. Existing packaging tests continue to validate the model artifact and its SHA-256 manifest.

## Security / Operational Considerations

No authentication, rate limiting, CORS policy, secrets, or transport deployment configuration is added at this stage. A future deployment should pin compatible sklearn/joblib versions, use a process manager and TLS boundary, limit request size, and monitor error/readiness signals.

## Limitations

This is a standalone local inference service, not integrated with the KrishiNect backend or frontend. Probabilities reflect the benchmark model rather than calibrated field certainty. The API has no agronomic thresholds or explanations by design.

## Local Run

From `ml-services/crop-recommendation`, run `uvicorn crop_recommendation.api.app:app --reload`. The API documents itself at `/docs` and `/redoc`.
