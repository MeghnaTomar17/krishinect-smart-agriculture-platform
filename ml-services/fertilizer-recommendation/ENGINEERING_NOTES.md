# Fertilizer Recommendation — Engineering Notes

This log records the evidence and decisions behind the module. The source of truth is the actual checked-in CSV, saved notebook outputs, result exports, fitted artifact metadata, and current service/backend/frontend implementation.

## Problem definition

The implemented target is one of 19 recorded fertilizer categories (`Fertilizer`) given nine input attributes. This is multiclass classification because the target is a named category, not a continuous quantity. The system has no dosage target or dosage calculation. It is a decision-support aid, not a definitive agronomic prescription.

## 1. Dataset provenance/version mismatch

The public dataset version described in a published paper and the actual repository CSV differed in version/row count. The workflow analyzed the actual file at `datasets/raw/crop_fertilizer_dataset.csv` (4,513 rows, 11 columns) and recorded its raw SHA-256 as `CE698D31A9D3544AAA8E149DA2DE1321CBB9E840020574654BC52D59CA691003`. It did not silently reconstruct or relabel the file to match publication figures. Consequently, metrics in this package apply to that CSV only; the data are not asserted to be field-validated ground truth.

## 2. Dataset limitations

The dataset covers five districts in Western Maharashtra, seven soil colors, 16 crops, and 19 fertilizer classes. Values are structured/recorded attributes and several are discretized. Class distribution is imbalanced: Urea is roughly 30.2% of rows. EDA also identified feature combinations associated with more than one label and rare classes with small supports. This raises label-noise and sampling uncertainty. There is no geographically independent or prospective field validation in the repository.

## 3. Preprocessing and leakage controls

Surrounding whitespace is normalized. `Link` is metadata and excluded; `Fertilizer` is the target and excluded from predictors. The stratified split uses `random_state=42`, yielding 3,610 train and 903 test rows. There is no class removal: all 19 labels are retained. One-hot encoding uses `handle_unknown="ignore"` and is fitted within training pipelines/folds. Test data were not used for model selection or tuning.

## 4. Feature engineering experiment

Candidates included `NPK_total`, nutrient ratios (`N_to_P`, `N_to_K`, `P_to_K`), `Dominant_Nutrient`, and `pH_category`. `NPK_std` was rejected as redundant; `Temperature_Rainfall_Index` was rejected as an experimental product without a sufficiently specific interpretation; crop/soil/district interaction features were not retained because of added cardinality and shortcut-learning risk, especially around district. Although the candidates were explored, the baseline result for Extra Trees was stronger with the original inputs (CV macro F1 0.926059) than with the engineered representation (0.865694). The original representation was therefore kept. This is an empirical model-specific selection, not a claim that feature engineering has no value in general.

## 5. Imbalance experiment

Control `class_weight=None` was compared to `balanced` and `balanced_subsample`. The saved imbalance summary selected the control under predefined acceptance criteria; the weighted variants did not provide sufficient improvement. SMOTENC was not run because `imbalanced-learn` was unavailable. Standard SMOTE was not used because interpolation over one-hot categorical inputs would produce inappropriate synthetic categorical values. No successful SMOTE experiment is claimed.

## 6. Baseline and advanced model selection

Baseline CV included a most-frequent Dummy, Logistic Regression, Decision Tree, Random Forest, Extra Trees, and HistGradientBoosting. Advanced comparison covered Extra Trees control, Random Forest, GradientBoosting, and HistGradientBoosting. Extra Trees on original inputs achieved CV macro F1 0.926059, balanced accuracy 0.927801, and weighted F1 0.934765 and remained selected. The Dummy accuracy was 0.302216. XGBoost was deliberately not carried into the final comparison: a separate label-encoding path would change the established representation and had not been validated. No result establishes that XGBoost is worse.

## 7. Hyperparameter search

`RandomizedSearchCV` evaluated 24 candidates. The fixed control's mean CV macro F1 was 0.926059; the best search candidate reached 0.877465. It also reduced balanced accuracy and weighted F1 versus control, so it failed the predefined acceptance rule. The fixed control was retained. Search did not establish that the model family cannot be improved; it establishes that these candidates did not replace the current control under the recorded protocol.

## 8. Final evaluation and error review

The saved final held-out report is based on 903 samples: accuracy 0.954596, balanced accuracy 0.977861, macro precision 0.965226, macro recall 0.977861, macro F1 0.971207, weighted precision 0.955100, weighted recall 0.954596, weighted F1 0.954613; 862 correct and 41 errors. These are development-dataset held-out metrics, not real-world farmer recommendation accuracy. Weak observed classes include Chilated Micronutrient, SSP, 10:26:26 NPK, MOP, and Urea. Confusions include Urea → 19:19:19 NPK, SSP → Chilated Micronutrient, MOP → DAP, Urea → SSP, and 19:19:19 NPK → Urea. Perfect scores on one- or few-record supports are unstable and should not be generalized.

## 9. Explainability

The SHAP notebook explains class contributions over the one-hot encoded fitted Extra Trees representation. Global importance places crop indicators (Wheat, Cotton, Sugarcane, Jowar) and numeric features such as Potassium, Phosphorus, Temperature, pH, Rainfall, and Nitrogen among the leading features. SHAP is a model-behavior explanation; it is not a causal estimate, agronomic validation, or evidence that changing a feature will change the recommended fertilizer safely. Rare classes have less explanatory support.

## 10. Model persistence and packaging

The exact fitted phase-10 pipeline was persisted and packaged without retraining. The package contains the preprocessing plus Extra Trees classifier, input schema, and metadata. Locked configuration is `ExtraTreesClassifier(n_estimators=200, random_state=42, class_weight=None, n_jobs=-1)`. Packaging checks expected class count and feature order. The artifact SHA-256 is `D4B13B0453A3949415948671CEA4E7D888A4FB8B47D8311A39F120C7DB542850`.

## 11. FastAPI inference service

The standalone service is inference-only. During app startup it verifies the expected checksum before deserialization, validates packaged pipeline structure/configuration, and loads once into app state. `GET /health` reports load state; `GET /model-info` reports safe package/model metadata; `POST /predict` performs exact-schema validation, categorical membership checks, prediction, and maximum `predict_proba` score calculation. Invalid request/category errors return 422, unavailable model returns 503, and unexpected inference errors return 500. Seven service tests cover health, valid prediction, invalid request forms, non-finite numeric values, metadata, and checksum enforcement.

## 12. Backend integration

The main FastAPI backend exposes `POST /api/v1/fertilizer-recommendation` through router → service → async `httpx` client → standalone ML service. The backend does not load the serialized model and does not import scikit-learn/model runtime dependencies. This keeps the model runtime and artifact isolated and follows the existing Crop Recommendation integration pattern. Five fertilizer backend tests and five Crop Recommendation regression tests are present; the recorded phase run passed all five in each suite. These integration tests mock the upstream service and are not evidence of live Docker traffic.

## 13. Frontend integration

The dedicated farmer-protected route `/fertilizer-recommendation` has request/response TypeScript types and an API service using the shared Axios client. The page collects nine values, validates input, and provides loading, error, and success states with category, model version, confidence score, and an explicit non-calibrated-confidence warning. The recorded `npm run build` passed. ESLint was not available in existing repository tooling and was not installed in this phase.

## 14. Docker deployment — deferred validation

The fertilizer Dockerfile, Compose service, health check, `8002:8000` host mapping, and backend service URL are implemented. Compose routes the backend to `http://fertilizer-recommendation:8000`; local backend development uses `http://127.0.0.1:8002`. Docker was unavailable during the validation phase and live runtime validation is intentionally deferred to the final KrishiNect deployment phase. Therefore Docker image build, Compose startup, service health, container-to-container prediction, a live E2E request, and live unavailable-service behavior remain **PENDING**.

## Viva / interview questions

**What is the ML problem?** Multiclass classification into 19 fertilizer labels from nine recorded crop, soil, nutrient, district, and environmental inputs.

**Why classification rather than regression?** The available target is a named fertilizer category. There is no dosage/quantity target to regress.

**Why Extra Trees?** It had the strongest recorded original-feature CV selection results: macro F1 0.926059, balanced accuracy 0.927801, and weighted F1 0.934765 among the evaluated candidates.

**Why macro F1?** It gives every class equal weight and exposes minority-class performance that a majority-dominated aggregate can hide.

**Why balanced accuracy?** It is average per-class recall and provides a class-aware view under imbalance.

**Why was class weighting rejected?** `balanced` and `balanced_subsample` did not meet the predefined improvement rule versus the unweighted control.

**Why was SMOTE not used?** `imbalanced-learn` was unavailable, and ordinary SMOTE over one-hot categories can create invalid interpolated category vectors. SMOTENC was not run.

**Why were engineered features not retained?** The evaluated engineered representation performed worse for the selected Extra Trees model (CV macro F1 0.865694 vs. 0.926059 on original features). They were evaluated, then omitted based on that comparison.

**Why didn't hyperparameter tuning improve the model?** In the 24-candidate RandomizedSearchCV run, the best candidate's macro F1 was 0.877465, below the control 0.926059, and failed the other acceptance checks.

**What does SHAP tell us? Is it causal?** It describes how encoded features contribute to this model's outputs. It is not causal and does not prove agronomic benefit or correctness.

**What does confidence mean? Why isn't it a probability?** It is the largest class `predict_proba` score emitted by the classifier. No calibration study tied it to real-world correctness frequency, so it is not a calibrated probability of a correct recommendation.

**Why is the ML model a separate service?** It isolates the model runtime and artifact behind a narrow HTTP contract so the main application can delegate inference independently.

**Why checksum the model?** To detect an artifact that differs from the locked package before deserialization and refuse unexpected model bytes.

**Why load the model once?** Startup loading avoids deserializing the artifact for every prediction and makes model availability visible through health state.

**Why doesn't the backend import scikit-learn?** The backend is an HTTP orchestrator; ML dependencies and model loading belong to the standalone inference service.

**What are the dataset limitations?** Western Maharashtra only, class imbalance, rare labels, recorded/discretized features, conflicting feature-label combinations, and a dataset version/row-count mismatch with a published paper. External field validation is absent.

**Can we claim 95% accuracy for farmers?** No. 95.46% is held-out accuracy on this development CSV split. It is not farmer-facing field accuracy.

**What is needed for production-grade agricultural validation?** Independent geographically and seasonally representative field observations, an agronomist-reviewed label protocol, prospective evaluation, subgroup/error review, safe workflow integration, and an operational monitoring plan. These have not yet been completed.

**What remains?** Docker build and Compose/live E2E validation; external/geographically independent and real-world agronomic validation; confidence calibration if probability semantics are needed; and monitoring/retraining strategy.

## Production-readiness checklist

### Completed

- [x] Dataset analysis and preprocessing
- [x] Feature engineering experiments and model selection
- [x] Held-out evaluation and error analysis
- [x] SHAP analysis
- [x] Model packaging and artifact integrity verification
- [x] ML inference API and seven service tests
- [x] Backend integration and automated backend test suites
- [x] Frontend integration and recorded production build

### Pending

- [ ] Docker image build
- [ ] Compose startup
- [ ] Live service health
- [ ] Live container-to-container E2E inference
- [ ] External/geographically independent validation
- [ ] Confidence calibration, if probability interpretation is required
- [ ] Real-world agronomic validation
- [ ] Continuous monitoring/retraining strategy

