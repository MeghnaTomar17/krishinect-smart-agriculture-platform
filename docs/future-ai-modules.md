# AI and intelligence module status

The root [roadmap.md](../roadmap.md) and AI/ML Engineering constitution define the authoritative direction. This document is a module status and integration note, not a model-development plan.

## Existing recommendation integrations

| Module | Current state | Boundary and limits |
|---|---|---|
| Crop Recommendation | Service, packaged artifact, FastAPI inference API, backend HTTP adapter and farmer UI exist. Deployment validation is incomplete. | Preserve the existing model, artifact, dataset, notebook and evaluation. Do not retrain or change model logic. |
| Fertilizer Recommendation | Inference service, verified pipeline artifact, backend HTTP adapter and farmer UI exist. Deployment validation is incomplete. | Preserve the existing model, artifact, dataset, notebook and evaluation. It predicts a fertilizer category, not dosage. |

Both modules should be treated as existing owner-maintained components. Their reported development metrics are not evidence of field validation.

## Planned modules

| Module | Backend adapter | Service/data status |
|---|---|---|
| Yield Prediction | Placeholder | Not implemented; model work is owner-reserved. |
| Price Forecasting | Placeholder | Needs traceable market history; model work is owner-reserved. |
| Disease Detection | Placeholder | Dataset and model work is owner-reserved. |
| Pest Prediction | No complete implementation | Model work is owner-reserved. |
| Weather Intelligence | Non-ML application slice implemented; ML remains placeholder | Provider-neutral contract, opt-in Open-Meteo adapter, cache, and farm forecast UI exist. Provider defaults disabled pending owner license/plan configuration. Weather ML/irrigation predictions are not implemented. |
| Smart Irrigation | Placeholder | Needs weather/soil inputs; no model implementation in this scope. |
| Agricultural Assistant / RAG | Placeholder | Application infrastructure may use self-hostable models; approved documents/runtime are required. |
| Model registry and monitoring | Not implemented | Governance and operations work remains. |

## Integration principles

1. Business services call an explicit adapter; they do not import model libraries or load artifacts.
2. Use timeouts, structured errors, readiness checks, and clear unavailable states.
3. Record model/version and data provenance where appropriate.
4. Do not invent datasets, documents, model outputs, or market/weather values.
5. Preserve the self-hostable, model-agnostic direction in the root roadmap; do not add proprietary hosted LLM APIs as a core dependency.

Any new training, dataset acquisition, experimentation, or model evaluation remains owner-reserved.
