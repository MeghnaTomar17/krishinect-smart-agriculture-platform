# Crop Recommendation Architecture

## Intended service boundary

The Crop Recommendation service is a future ML service, isolated from the KrishiNect backend. The backend will call its API only after an explicit service contract and inference implementation are introduced.

```text
                 KrishiNect Frontend
                         |
                         v
                 KrishiNect Backend
                         |
                    HTTP/API
                         |
                         v
             Crop Recommendation Service
                         |
          +--------------+--------------+
          |                             |
          v                             v
   Preprocessing /              Trained Model
   Feature Pipeline             Artifact
          |                             |
          +-------------+---------------+
                        |
                        v
                  Prediction
                        |
                        v
                Explanation Layer
```

The diagram describes the intended future system, not implemented components. This task adds no API endpoint, preprocessing pipeline, model artifact, prediction logic, or explanation layer.

## Code and artifact boundaries

```text
Experimentation:      notebooks/
Production ML:        src/
Testing:              tests/
Generated artifacts:  artifacts/
```

Notebooks may investigate hypotheses, but reusable logic belongs in `src/` with tests in `tests/`. Generated artifacts are not source code and are ignored by Git except for `artifacts/.gitkeep`.

## Integration status

`backend/app/ai_modules/crop_recommendation/client.py` remains an intentional `NotImplementedError` adapter. It does not call this package yet, preserving the existing microservice boundary without implying a working inference service.
