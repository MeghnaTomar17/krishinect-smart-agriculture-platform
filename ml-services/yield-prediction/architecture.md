# Yield Prediction – Architecture (Phase 2 Placeholder)

## Overview
Microservice for yield prediction – not implemented in Phase 1.

## Planned Stack
- Python 3.11+, FastAPI inference API
- Scikit-learn / XGBoost / PyTorch as appropriate
- Model artifacts in object storage

## Integration
- Called by `backend/app/ai_modules/yield_prediction/`
- Auth via internal service token (TBD)

## Data
- Training data under `datasets/`
- Feature pipeline TBD

## TODO
- Define OpenAPI contract
- Add training pipeline
- Add monitoring and drift detection
