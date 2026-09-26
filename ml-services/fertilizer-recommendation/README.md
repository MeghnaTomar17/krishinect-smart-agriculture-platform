# Fertilizer Recommendation System

## Purpose and scope

The module classifies a field record into one of 19 fertilizer categories from crop, soil, nutrient, district, and environmental inputs. It is a multiclass classification decision-support component. It does **not** predict fertilizer dosage and is not an absolute agronomic prescription system. Recommendations should be interpreted with local agronomic expertise.

## Architecture

```text
React frontend
    ↓
Main FastAPI backend
    ↓ async HTTP
Standalone Fertilizer ML FastAPI service
    ↓
Serialized preprocessing + Extra Trees pipeline
```

The React page collects and validates the nine inputs and displays the result. The main backend validates its public request contract and delegates through an async `httpx` client; it does not load the model or import ML dependencies. The standalone service owns categorical validation, startup artifact verification, model loading, and inference. The fitted preprocessing and classifier travel together in the serialized pipeline.

## Contracts

### Inputs

The ML service accepts exactly these fields (additional fields are rejected):

| Field | Type |
|---|---|
| `District_Name` | string |
| `Soil_color` | string |
| `Crop` | string |
| `Nitrogen` | number |
| `Phosphorus` | number |
| `Potassium` | number |
| `pH` | number |
| `Rainfall` | number |
| `Temperature` | number |

Categorical values must occur in the packaged input schema; numeric values must be finite. `Link` is dataset metadata and is not accepted as model input. The target `Fertilizer` is never an input.

### Output

The ML response provides `predicted_fertilizer`, `confidence`, `model_version`, and a `confidence_note`. The score is the maximum class value from `predict_proba`: **“Model confidence score; not a calibrated real-world probability.”**

## Development result

The actual raw CSV used for development has 4,513 rows and 11 columns. Training-only cross-validation selected the original nine-feature representation and an `ExtraTreesClassifier`. The final held-out split has 903 records. Its measured accuracy was 0.954596 (862 correct, 41 errors); this is a result on the selected development dataset, not a measured rate of correct recommendations for farmers. See [MODEL_CARD.md](MODEL_CARD.md) for metrics, limitations, and evaluation details, and [ENGINEERING_NOTES.md](ENGINEERING_NOTES.md) for development decisions and interview preparation.

## Service endpoints

- `GET /health` reports service status and whether the model is loaded.
- `GET /model-info` reports model type, class/input counts, locked parameters, and package version.
- `POST /predict` accepts one exact-schema request and returns one class prediction.

The application checks the locked SHA-256 and package metadata, loads the pipeline once during FastAPI startup, and refuses to start if verification or loading fails. Invalid input is returned as HTTP 422; unavailable model state as 503; an unexpected prediction failure as 500.

The ML service has seven API tests covering health, valid prediction, schema rejection, non-finite values, model metadata, and checksum enforcement. Backend test files currently contain five fertilizer tests and five Crop Recommendation regression tests. The documented phase result for those backend suites is five passed in each suite; these tests exercise mocked backend-to-service behavior and do not establish live container-to-container inference.

## Frontend and backend routes

- Farmer-facing route: `/fertilizer-recommendation` (farmer-protected).
- Main backend endpoint: `POST /api/v1/fertilizer-recommendation`.
- Standalone ML endpoint: `POST /predict`.

The frontend uses dedicated TypeScript request/response types and the shared Axios client. Its nine-input form includes validation, loading/error/success states, prediction, confidence, model version, and the non-calibrated-confidence warning. The recorded `npm run build` result is passed. ESLint was not available in existing repository tooling and was not installed in this phase.

## Deployment status

The intended Compose path is frontend → backend → `fertilizer-recommendation:8000`. The backend local-development URL is `ML_FERTILIZER_RECOMMENDATION_URL=http://127.0.0.1:8002`; Compose sets it to `http://fertilizer-recommendation:8000`. A service Dockerfile, Compose service, health check, and host port mapping `8002:8000` exist. **Docker/Compose runtime validation is PENDING.** Docker was unavailable during validation, so image build, Compose startup, live health, container-to-container inference, live end-to-end request, and live unavailable-service behavior have not been validated.

