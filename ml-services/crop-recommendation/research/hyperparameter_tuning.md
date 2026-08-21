# Crop Recommendation Hyperparameter Tuning

## Experimental Protocol

Only the fixed 1,540-row training partition was used for tuning. The 330-row validation partition was used once after search for sanity checking; the 330-row test partition was untouched.

## Cross-Validation Strategy

Five-fold shuffled `StratifiedKFold` with `RANDOM_STATE = 42` optimized macro F1. Stratification preserves crop representation in folds; macro F1 weights every crop equally.

## Search Spaces and Budget

Extra Trees and Random Forest each sampled 8 candidates across tree count, depth, split/leaf minimums, and max features. HistGradientBoosting sampled 2 candidates across learning rate, iterations, leaf nodes, depth, and leaf size. The reduced, non-exhaustive budget was justified by the slow prior HistGradientBoosting benchmark.

## Results

| Model | CV Macro F1 | CV Std | CV Min | CV Max | Search Time (s) | Validation Macro F1 |
|---|---:|---:|---:|---:|---:|---:|
| Random Forest | 0.9941 | 0.0038 | 0.9902 | 1.0000 | 10.4301 | 0.9909 |
| Extra Trees | 0.9928 | 0.0053 | 0.9835 | 1.0000 | 15.7334 | 0.9970 |
| HistGradientBoosting | 0.9922 | 0.0016 | 0.9902 | 0.9935 | 13.3592 | 0.9878 |

## Best Parameters

- Extra Trees: `n_estimators=300`, `max_depth=None`, `min_samples_split=2`, `min_samples_leaf=1`, `max_features=None`.
- Random Forest: `n_estimators=400`, `max_depth=None`, `min_samples_split=4`, `min_samples_leaf=2`, `max_features=log2`.
- HistGradientBoosting: `learning_rate=0.15`, `max_iter=300`, `max_leaf_nodes=63`, `max_depth=10`, `min_samples_leaf=30`.

## CV Stability and Validation Sanity Check

HistGradientBoosting has the lowest fold variation, while Random Forest has the highest CV mean. Extra Trees has the best validation macro F1 (0.9970). Validation-minus-CV differences are +0.0042 (Extra Trees), -0.0032 (Random Forest), and -0.0044 (HistGradientBoosting); these are small and do not alone diagnose overfitting.

## Candidate Selection

**Provisional final candidate: Extra Trees.** Its CV result is near ceiling, its validation sanity check is strongest, and search cost is reasonable. Random Forest remains a close stable alternative. This is not final selection; the locked test set remains unobserved.

## Limitations

The search was non-exhaustive, used only one original validation split, did not use the test set, and did not use feature engineering, scaling, SHAP, or LIME.
