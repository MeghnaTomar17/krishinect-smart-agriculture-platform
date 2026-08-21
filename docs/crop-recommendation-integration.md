# Crop Recommendation Backend Integration

## Architecture

```text
React frontend
    ↓ HTTP
KrishiNect backend (`POST /api/v1/crop-recommendation`)
    ↓ HTTP (one request, 3-second timeout)
Crop Recommendation ML service (`POST /predict`)
    ↓
Packaged Extra Trees artifact
```

The backend only validates the application request, makes an HTTP request, and translates service failures. It does not import sklearn/joblib, load a model artifact, read the dataset, or reproduce inference logic.

## Frontend Experience

Farmers access the protected `/crop-recommendation` page from the dashboard navigation. The React page calls only the KrishiNect backend endpoint through the shared Axios client; it has no ML-service URL, model artifact, or model implementation knowledge. It collects the seven feature inputs, shows an accessible loading state, and displays the returned recommendation, **model confidence** (not a field-success guarantee), top three predictions, and a summary of the submitted conditions. Validation and temporary-service failures are phrased for users without exposing implementation details. The responsive two-column layout collapses to one column on small screens.

## Configuration

Set `ML_CROP_RECOMMENDATION_URL` to the ML service base URL; its local default is `http://127.0.0.1:8001`. `CROP_RECOMMENDATION_SERVICE_URL` is also accepted as an environment alias. The backend uses one explicit 3-second timeout and does not retry synchronous predictions.

## Request Contract

`POST /api/v1/crop-recommendation` accepts exactly these finite numeric fields: `N`, `P`, `K`, `temperature`, `humidity`, `ph`, and `rainfall`. Missing fields, unexpected fields, strings, NaN, and infinity are rejected with HTTP 422 before the ML client is called.

## Response Contract

The backend preserves the ML response: `crop`, probability-based `confidence`, three descending `top_predictions`, and `model_version`. It neither recalculates probabilities nor hard-codes crop mappings or versions.

## Error Handling

| Situation | Backend response |
|---|---|
| Invalid request input | 422 |
| Connection failure or 3-second timeout | 503 without URL/exception details |
| ML 500 or malformed/unexpected ML response | 502 without model/internal details |

The backend liveness endpoint remains independent of the ML service. The ML client also offers a diagnostic `GET /health/ready` probe, but prediction calls do not add a readiness request first.

## Testing

Backend tests mock the ML HTTP boundary; they do not require the ML process. They cover success, precise request mapping, validation short-circuiting, deterministic response preservation, upstream 500 translation, and service-unavailable translation. The ML service retains its separate artifact/inference test suite.

## Local Operation

Start the ML service from `ml-services/crop-recommendation` with `uvicorn crop_recommendation.api.app:app --port 8001`. Start the backend from `backend` using its normal Uvicorn entry point. Then send the seven-field payload to `http://127.0.0.1:8000/api/v1/crop-recommendation` (or the backend's configured port). The frontend is intentionally not changed in this stage.

An actual local two-process check was completed with those ports: the backend forwarded the request and returned `rice`, confidence `0.6966666666666667`, top predictions `rice`, `jute`, and `apple`, and model version `1.0.0`.

## Operational Notes

The current timeout is intentionally much larger than the local ML p95 (~123 ms) to accommodate normal local process overhead while bounding an unavailable dependency. Future deployment should manage service discovery, authentication, observability, and retry policy based on real operating data.
