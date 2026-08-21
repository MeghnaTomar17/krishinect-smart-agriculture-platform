# Crop Recommendation Baseline Results

## Experimental Setup

The validated raw dataset was split through the shared deterministic, stratified 70/15/15 helper with `RANDOM_STATE = 42`: 1,540 training rows and 330 validation rows. The seven original features were used. All reported metrics use validation predictions only; the 330-row test partition was not used for fitting, prediction, scoring, or inspection.

## Models

- DummyClassifier: `most_frequent` strategy, class-frequency sanity baseline.
- Logistic Regression: `max_iter=2000`, `random_state=42`, with training-fitted StandardScaler.
- KNN: `n_neighbors=5`, with training-fitted StandardScaler.
- Decision Tree: `random_state=42`, using original unscaled features.

## Results

| Model | Scaling | Accuracy | Macro Precision | Macro Recall | Macro F1 | Weighted F1 | Training Time (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| KNN (k=5) | StandardScaler | 0.9848 | 0.9861 | 0.9848 | 0.9848 | 0.9848 | 0.0226 |
| Decision Tree | Unscaled | 0.9758 | 0.9760 | 0.9758 | 0.9755 | 0.9755 | 0.0437 |
| Logistic Regression | StandardScaler | 0.9667 | 0.9680 | 0.9667 | 0.9665 | 0.9665 | 0.2368 |
| Dummy (most frequent) | None | 0.0455 | 0.0021 | 0.0455 | 0.0040 | 0.0040 | 0.0030 |

Training time is supporting information only. KNN is the best validation baseline, not a final model selection.

## Per-Class Findings

Apple, banana, chickpea, coconut, coffee, grapes, kidneybeans, mango, mungbean, muskmelon, and watermelon achieved F1 of 1.00 across all learned baselines. The lowest mean F1 across learned baselines is mothbeans (0.8879), followed by rice (0.8963), lentil (0.9086), and jute (0.9144). KNN improves mothbeans and lentil over the other baselines; these are one-split observations, not causal explanations.

## Interpretation

Every learned baseline dramatically exceeds the 4.55% dummy accuracy, showing useful class-discriminating structure beyond class frequency. Logistic Regression is strong but trails nonlinear KNN and Decision Tree. KNN has the highest validation macro F1 (0.9848), with Decision Tree close behind (0.9755).

## EDA Connection

The high validation results are consistent with EDA: crop-conditional distributions were strongly structured, particularly for K, humidity, P, and rainfall. The result does not establish leakage or production generalization; it supports the hypothesis that this benchmark can be highly separable.

## Limitations

- One fixed validation split; no cross-validation yet.
- No hyperparameter optimization.
- Test set intentionally untouched.
- No advanced ensemble, boosting, SVM, or neural-network model.
- No feature engineering or feature selection.

## Next Step

Advanced model benchmarking under the same fixed split and train-only preprocessing boundary.
