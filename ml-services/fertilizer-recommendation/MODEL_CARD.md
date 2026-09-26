# Fertilizer Recommendation System — Model Card

## 1. Model Summary

An inference-only, 19-class fertilizer-category classifier. The deployed artifact is a fitted scikit-learn pipeline consisting of a `ColumnTransformer` and `ExtraTreesClassifier`. It predicts a category from nine field attributes; it does not estimate a quantity or dosage.

## 2. Intended Use

Use as an informational decision-support aid for cases represented by the development data, with interpretation by a qualified local agronomist. The interface presents a model-generated category and model score.

## 3. Out-of-Scope Use

Do not treat output as a definitive prescription, dosage, safety determination, or substitute for soil testing and professional agronomic advice. Do not assume validated accuracy outside the represented dataset, districts, crops, categories, or measurement process.

## 4. Dataset

The actual CSV used is `datasets/raw/crop_fertilizer_dataset.csv` (raw-file SHA-256 recorded in notebook outputs: `CE698D31A9D3544AAA8E149DA2DE1321CBB9E840020574654BC52D59CA691003`). EDA reports 4,513 rows and 11 original columns: `District_Name`, `Soil_color`, `Nitrogen`, `Phosphorus`, `Potassium`, `pH`, `Rainfall`, `Temperature`, `Crop`, `Fertilizer`, and `Link`. The data represent five districts, seven soil colors, 16 crops, and 19 fertilizer classes. `Link` is metadata and was excluded from machine learning.

Labels are imbalanced: Urea is the largest class, approximately 30.2% (1,364 of 4,513 records). The development record notes a row-count/version mismatch between the public dataset and a published paper. The team used and checksummed the CSV actually present; it did not silently reconcile it to the paper. Repository evidence does not establish field-validated ground truth or representativeness. Geographic coverage is limited to Western Maharashtra.

## 5. Input Features

The ordered raw inference fields are: `District_Name`, `Soil_color`, `Crop`, `Nitrogen`, `Phosphorus`, `Potassium`, `pH`, `Rainfall`, and `Temperature`. District, soil color, and crop are categorical; the other six inputs are numeric. The service validates categories against its packaged schema and rejects missing/extra fields and non-finite numeric values.

## 6. Target Classes

`10:10:10 NPK`, `10:26:26 NPK`, `12:32:16 NPK`, `13:32:26 NPK`, `18:46:00 NPK`, `19:19:19 NPK`, `20:20:20 NPK`, `50:26:26 NPK`, `Ammonium Sulphate`, `Chilated Micronutrient`, `DAP`, `Ferrous Sulphate`, `Hydrated Lime`, `MOP`, `Magnesium Sulphate`, `SSP`, `Sulphur`, `Urea`, and `White Potash`.

## 7. Preprocessing

Notebook workflow normalizes surrounding whitespace and makes a stratified train/test split with `random_state=42`: 3,610 training rows and 903 held-out rows. The target is kept separate from predictors and `Link` is removed. All 19 target classes are retained. Within each training pipeline/fold, categorical processing uses `OneHotEncoder(handle_unknown="ignore")`; numeric features pass through. Fitting preprocessing only within training data/folds avoids fitting category vocabulary on held-out data. The final package metadata records the original raw field order and original-feature representation.

## 8. Feature Engineering

Evaluated candidates included `NPK_total`, `N_to_P`, `N_to_K`, `P_to_K`, `Dominant_Nutrient`, and `pH_category`. Rejected candidates included `NPK_std`, `Temperature_Rainfall_Index`, and crop/soil/district categorical interactions. Although a candidate engineered representation was evaluated, Extra Trees cross-validation performed better on the original representation: macro F1 0.926059 versus 0.865694. The deployed artifact records no engineered input features. Engineering was tested; the simpler original representation was retained on measured model-selection evidence.

## 9. Model Selection

Baseline cross-validation compared a most-frequent Dummy baseline, Logistic Regression, Decision Tree, Random Forest, Extra Trees, and HistGradientBoosting. Advanced comparison included Extra Trees control, Random Forest, GradientBoosting, and HistGradientBoosting. Extra Trees on original features had the strongest control CV metrics: macro F1 0.926059 (std 0.048113), balanced accuracy 0.927801, and weighted F1 0.934765. The most-frequent Dummy baseline accuracy was 0.302216. XGBoost was deliberately omitted from the final comparison because using it would require a separate label-encoding representation that had not been validated; no claim that XGBoost was inferior is made.

## 10. Final Model Configuration

`ExtraTreesClassifier(n_estimators=200, random_state=42, class_weight=None, n_jobs=-1)` within the fitted preprocessing pipeline. The exact fitted pipeline was persisted; packaging did not retrain it.

## 11. Evaluation

Selection used training-only cross-validation. Final evaluation was performed once on the stratified held-out development split (903 samples, all 19 classes). The exact recorded metrics are:

| Metric | Result |
|---|---:|
| Accuracy | 0.954596 |
| Balanced accuracy | 0.977861 |
| Macro precision | 0.965226 |
| Macro recall | 0.977861 |
| Macro F1 | 0.971207 |
| Weighted precision | 0.955100 |
| Weighted recall | 0.954596 |
| Weighted F1 | 0.954613 |

There were 862 correct predictions and 41 errors. These are held-out results on the selected development dataset. They are **not** evidence of 95.46% real-world field recommendation accuracy.

Class-aware metrics are important because class supports differ: macro F1 weights classes equally, while balanced accuracy is mean per-class recall. Per-class results identify weaker observed F1 for Chilated Micronutrient (0.8936; support 22), SSP (0.8970; support 83), 10:26:26 NPK (0.9032; support 31), MOP (0.9554; support 114), and Urea (0.9556; support 273). Some apparent perfect class scores have very small test support and should not be overinterpreted.

## 12. Error Analysis

The confusion matrix includes Urea → 19:19:19 NPK (5 cases), SSP → Chilated Micronutrient (4), MOP → DAP (4), Urea → SSP (4), and 19:19:19 NPK → Urea (3). The weakest-class list also highlights SSP, 10:26:26 NPK, MOP, Urea, and Chilated Micronutrient. These are dataset-label confusions, not confirmed agronomic equivalences; further expert review and independent observations are needed.

## 13. Explainability

The SHAP workflow explains the fitted model over its one-hot encoded representation. Global top features by mean absolute SHAP included `Crop_Wheat`, `Crop_Cotton`, `Crop_Sugarcane`, Potassium, Phosphorus, Temperature, pH, `Crop_Jowar`, Rainfall, and Nitrogen. SHAP describes model behavior/contribution in relation to this fitted model and data; it does not establish agricultural causality, correctness, or treatment benefit. Rare classes have limited explanatory evidence.

## 14. Confidence Interpretation

The API returns the maximum value from the classifier's `predict_proba` output for the predicted class. It is a model confidence score, not a calibrated real-world probability. No probability calibration or correspondence to a farmer-facing success probability is established.

## 15. Limitations

- Dataset geography is five districts in Western Maharashtra; external or geographically independent generalization has not been validated.
- The CSV's provenance/version differs in row count from a cited paper; the actual repository CSV is the basis for all reported analysis.
- The dataset is imbalanced, includes rare classes, and the EDA identified conflicting labels for matching feature combinations.
- Inputs are recorded/discretized dataset attributes; the repository does not establish the measurement protocol's field reliability.
- Held-out data come from the same dataset and do not substitute for prospective or field validation.
- Output is a category only; no dosage, local regulation check, soil-test workflow, or agronomic safety constraint is implemented.

## 16. Known Risks

Distribution shift, inconsistent measurements, label noise/conflicting labels, majority-class influence, sparse classes, unsupported input categories, user interpretation of score as probability, and treating a category as a dosage prescription. The service rejects unsupported categorical values, but input validation does not establish agronomic suitability.

## 17. Deployment

The standalone FastAPI service provides `GET /health`, `GET /model-info`, and `POST /predict`. It loads the fitted artifact once at startup after integrity checks. The backend exposes `POST /api/v1/fertilizer-recommendation` and delegates asynchronously over HTTP; React uses `/fertilizer-recommendation`. Local backend development points to `http://127.0.0.1:8002`; Compose configures `http://fertilizer-recommendation:8000`. Dockerfile, Compose service, health check, and `8002:8000` host mapping exist. Docker/Compose execution remains **PENDING** and has not been live-validated.

The service has seven tests covering health, valid prediction, missing/extra/forbidden input, non-finite values, model info, and checksum enforcement. Backend fertilizer integration and Crop Recommendation regression suites each have five tests; the phase result recorded is five passed per suite. Frontend `npm run build` is recorded as passed; ESLint was unavailable in existing tooling and was not installed.

## 18. Integrity / Artifact Verification

Artifact: `artifacts/final_model/fertilizer_recommendation_pipeline.joblib`.

Locked SHA-256: `D4B13B0453A3949415948671CEA4E7D888A4FB8B47D8311A39F120C7DB542850`.

At startup the inference service hashes the artifact and compares it with the locked value before calling `joblib.load`. It then checks pipeline steps, classifier type/configuration, raw feature order, and class count. The checksum was independently recomputed during this documentation checkpoint and matched. This is artifact integrity checking, not a signature or proof of model quality.

## 19. Validation Status

### Completed

- Dataset EDA and provenance recorded for the actual CSV.
- Preprocessing, training-only CV, model selection, held-out evaluation, SHAP, artifact packaging, and checksum verification.
- Seven ML service API tests; five fertilizer backend tests; five Crop Recommendation regression tests. The phase's recorded test outcomes are passed for these suites.
- Frontend build recorded as passed.
- Backend and frontend contract integration implemented.

### Pending / not established

- Docker image build, Compose startup, live service health, container-to-container inference, live end-to-end request, and live unavailable-service behavior (Docker unavailable during this validation).
- External/geographically independent validation and real-world agronomic validation.
- Confidence calibration if a probability interpretation is needed.
- Production monitoring and a continuous monitoring/retraining strategy.
