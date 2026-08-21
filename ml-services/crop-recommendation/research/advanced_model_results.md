# Crop Recommendation Advanced Model Results

## Experimental Setup

All models use the shared fixed 70/15/15 stratified split with `RANDOM_STATE = 42`, seven original numerical features, and validation-only metrics. The test partition was not used for fitting, prediction, scoring, plots, or feature importance. Tree/boosting families use unscaled features. XGBoost labels are encoded by the shared training-fitted encoder and decoded before reporting.

## Models Evaluated

- Random Forest: 300 trees, `random_state=42`, `n_jobs=-1`.
- Extra Trees: 300 trees, `random_state=42`, `n_jobs=-1`.
- HistGradientBoosting: 200 iterations, 0.1 learning rate, 31 leaf nodes, `random_state=42`.
- XGBoost: 300 trees, depth 6, 0.1 learning rate, 0.8 subsampling and column sampling, multiclass soft probability objective, `random_state=42`, `n_jobs=-1`.

## Results

| Model | Family | Scaling | Accuracy | Macro Precision | Macro Recall | Macro F1 | Weighted F1 | Training Time (s) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Extra Trees | Extremely randomized trees | Unscaled | 0.9970 | 0.9972 | 0.9970 | 0.9970 | 0.9970 | 1.5207 |
| Random Forest | Bagged trees | Unscaled | 0.9909 | 0.9915 | 0.9909 | 0.9909 | 0.9909 | 1.9179 |
| HistGradientBoosting | Histogram gradient boosting | Unscaled | 0.9879 | 0.9890 | 0.9879 | 0.9878 | 0.9878 | 58.2670 |
| KNN (k=5) | Distance-based | StandardScaler | 0.9848 | 0.9861 | 0.9848 | 0.9848 | 0.9848 | 0.0427 |
| XGBoost | Gradient-boosted trees | Unscaled | 0.9848 | 0.9861 | 0.9848 | 0.9848 | 0.9848 | 13.6882 |
| Decision Tree | Tree | Unscaled | 0.9758 | 0.9760 | 0.9758 | 0.9755 | 0.9755 | 0.0378 |
| Logistic Regression | Linear | StandardScaler | 0.9667 | 0.9680 | 0.9667 | 0.9665 | 0.9665 | 0.1846 |

The separate dummy sanity baseline reaches 0.0455 validation accuracy.

## Per-Class Findings

Many classes have F1 of 1.00 across the full learned-model comparison. Extra Trees improves several previously less-perfect classes to 1.00 F1, including mothbeans, lentil, blackgram, maize, orange, pigeonpeas, and pomegranate. Rice and jute remain among the less consistently perfect classes, although advanced-model F1 values remain high. These are descriptive validation observations only.

## Feature Importance

| Feature | Random Forest | Extra Trees | XGBoost |
|---|---:|---:|---:|
| humidity | 0.2133 | 0.2140 | 0.1968 |
| rainfall | 0.2180 | 0.1964 | 0.1944 |
| K | 0.1760 | 0.1888 | 0.1645 |
| P | 0.1512 | 0.1417 | 0.1826 |
| N | 0.1088 | 0.1173 | 0.1213 |
| temperature | 0.0788 | 0.0866 | 0.0831 |
| ph | 0.0539 | 0.0551 | 0.0573 |

Tree-based importance reflects usefulness to these fitted models, not causal agricultural relationships. Humidity, rainfall, K, and P rank highest overall, broadly agreeing with EDA.

## Baseline vs Advanced Comparison

Extra Trees, Random Forest, and HistGradientBoosting exceed the KNN baseline on this fixed validation split. XGBoost matches KNN. Every advanced family exceeds Logistic Regression. High performance is consistent with the EDA's structured class-conditional distributions, but does not make advanced models unnecessary without robust evaluation.

## Interpretation

Extra Trees is the leading validation candidate, followed by Random Forest and HistGradientBoosting. This is not a final model selection: only one validation split has been used, no hyperparameter optimization has occurred, and the locked test partition remains untouched.

## Candidate Models for Tuning

Prioritize Extra Trees, Random Forest, and HistGradientBoosting. Investigate their tree count/depth/leaf and feature-sampling controls; for HistGradientBoosting, investigate iteration count, learning rate, leaf nodes, depth, and minimum leaf size. XGBoost parameters may be revisited after determining whether its validation parity with KNN persists under robust evaluation.

## Limitations

- One fixed validation split; no cross-validation.
- No hyperparameter optimization.
- Test set untouched.
- No SHAP or LIME analysis.
- No feature engineering or feature selection.
