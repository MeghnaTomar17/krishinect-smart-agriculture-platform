# Crop Recommendation Production Readiness Checklist

Audit date: 2026-08-21

- [x] Dataset integrity verified — SHA-256 matches the documented raw dataset.
- [x] Dataset provenance documented.
- [x] Reproducible preprocessing — deterministic stratified 70/15/15 split, original feature ordering, and seed 42 documented.
- [x] Leakage checks passed.
- [x] Baselines evaluated.
- [x] Advanced models evaluated.
- [x] Hyperparameter tuning documented.
- [x] Locked test evaluation completed.
- [x] Explainability completed.
- [x] Artifact packaged.
- [x] Artifact integrity verified.
- [x] ML API implemented.
- [x] ML API validation implemented.
- [x] Backend integration implemented.
- [x] Frontend integration implemented.
- [x] Cross-layer contracts verified.
- [x] Error handling verified.
- [x] Security review completed.
- [x] Dependency review completed — see noted package-locking and ESLint issues below.
- [x] ML and dedicated backend integration tests passed.
- [x] Frontend build passed.
- [ ] End-to-end browser verification completed — manual steps are documented because the audit browser policy blocked localhost navigation.
- [x] Limitations documented.

## Remaining readiness notes

1. Add a pinned environment/lockfile before external deployment to make joblib/scikit-learn compatibility fully reproducible.
2. Restore the existing frontend lint tooling by adding/configuring ESLint, or remove the stale script by separate project-maintenance decision.
3. Resolve the unrelated backend asyncpg/event-loop test issue before treating the entire KrishiNect application test suite as green.

## Manual browser verification

1. Run the ML service: `uvicorn crop_recommendation.api.app:app --reload --port 8001` from `ml-services/crop-recommendation`.
2. Run the backend from `backend` on port 8000.
3. Run the frontend from `frontend` with `npm run dev`.
4. Sign in as a farmer, open `/crop-recommendation`, and enter `N=90`, `P=42`, `K=43`, `temperature=25.6`, `humidity=82`, `ph=6.5`, `rainfall=203`.
5. Confirm the UI shows a model-confidence label, three prediction rows, input summary, and no ML-service URL or internal error details.
