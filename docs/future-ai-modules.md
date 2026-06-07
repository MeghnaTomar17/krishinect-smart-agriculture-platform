# Future AI Modules (Phase 2 – Placeholders Only)

Phase 1 must **not** implement ML inference. This document describes planned modules and integration points.

## Module Matrix

| Module | Backend Adapter | ML Service | Primary Inputs | Output |
|--------|-----------------|------------|----------------|--------|
| Crop Recommendation | `ai_modules/crop_recommendation/` | `ml-services/crop-recommendation/` | Soil, weather, location | Ranked crops |
| Yield Prediction | `ai_modules/yield_prediction/` | `ml-services/yield-prediction/` | Crop, area, history | Yield estimate |
| Price Forecasting | `ai_modules/price_forecasting/` | `ml-services/price-forecasting/` | `mandi_prices` history | Price trend |
| Disease Detection | `ai_modules/disease_detection/` | `ml-services/disease-detection/` | Crop images | Disease label |
| Weather Intelligence | `ai_modules/weather_intelligence/` | `ml-services/weather-intelligence/` | Lat/lon | Alerts, forecasts |
| Smart Irrigation | `ai_modules/irrigation_engine/` | `ml-services/irrigation-engine/` | Weather, soil moisture | Schedule |
| AI Assistant | `ai_modules/ai_assistant/` | `ml-services/ai-assistant/` | Natural language | Multilingual replies |
| Analytics Dashboard | Frontend `Analytics.tsx` | Multiple services | Aggregates | Insights UI |

## Integration Pattern

1. **Service** layer calls **ai_modules client** (HTTP to `ml-services`)
2. Client uses circuit breaker, timeout, and structured errors
3. Results stored optionally in DB or cache for audit
4. Long-running jobs → queue (Celery/SQS) in later phases

## Planned Technology Stack

- Tabular ML: Scikit-learn, XGBoost
- Deep learning: PyTorch (disease detection, assistant embeddings)
- LLM orchestration: LangChain + vector DB for assistant RAG
- Feature store: TBD (may start with PostgreSQL materialized views)

## Data Dependencies

| Module | Dataset Location |
|--------|------------------|
| Mandi forecasting | `mandi_prices`, `datasets/processed/` |
| Disease detection | `datasets/raw/` image corpora |
| Recommendation | Soil/weather APIs + internal features |

## Governance

- Model versioning and rollback
- Bias/fairness review for recommendations
- Farmer-facing explanations for AI outputs

## Do Not Implement in Phase 1

- Training pipelines
- Model weights in repo
- Production inference endpoints (stubs only)

See each `ml-services/*/architecture.md` for service-level design.
