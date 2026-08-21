# Final Evaluation

## Final Model

Frozen Extra Trees: 300 estimators, unlimited depth, split minimum 2, leaf minimum 1, all features, `random_state=42`, `n_jobs=-1`.

## Training Protocol

The model was trained once on 1,870 development observations (the fixed 1,540 training plus 330 validation rows), using the original seven unscaled features. The label encoder was fit on development labels only.

## Locked Test Set and Metrics

The one-time locked test evaluation used 330 observations, 15 for each of 22 classes.

| Metric | Test Score |
|---|---:|
| Accuracy | 0.996970 |
| Macro Precision | 0.997159 |
| Macro Recall | 0.996970 |
| Macro F1 | 0.996966 |
| Weighted F1 | 0.996966 |

## Per-Class and Confusion Analysis

Twenty-one crop classes were predicted correctly for all 15 test observations. Rice had one error: one rice observation was predicted as jute. Rice recall was 0.9333; jute precision was 0.9375. No other test misclassification occurred.

## CV vs Validation vs Test

Extra Trees: CV macro F1 0.9928; prior validation macro F1 0.9970; final test macro F1 0.9970. The results are consistent and do not justify post-test tuning.

## Final Assessment and Decision

Extra Trees is selected as the **final candidate model for the current dataset and experimental protocol**. This is not evidence of guaranteed real-world agricultural generalization: the benchmark has 2,200 highly structured, balanced observations with strong class separability.

## Next Stage

Explainable AI and model interpretation. No model artifact or service was created.
