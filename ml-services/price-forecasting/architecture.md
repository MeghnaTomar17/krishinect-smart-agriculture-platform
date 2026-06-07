# Price Forecasting – Architecture (Phase 2 Placeholder)

## Overview
Microservice for price forecasting – not implemented in Phase 1.

## Planned Stack
- Python 3.11+, FastAPI inference API
- Scikit-learn / XGBoost / PyTorch as appropriate
- Model artifacts in object storage

## Integration
- Called by `backend/app/ai_modules/price_forecasting/`
- Auth via internal service token (TBD)

## Data
- Training data under `datasets/`
- Feature pipeline TBD

## TODO
- Define OpenAPI contract
- Add training pipeline
- Add monitoring and drift detection
