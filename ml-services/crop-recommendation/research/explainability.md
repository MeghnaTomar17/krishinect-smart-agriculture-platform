# Explainability: frozen Extra Trees model

## Explainability Objective

Interpret the already frozen Extra Trees crop classifier, not improve it. The model was reproduced with its locked parameters and trained once on the same 1,870-observation development set (training plus validation). SHAP results were not used for model selection, tuning, feature engineering, or retraining.

## SHAP Method

`shap.TreeExplainer` was used because it is specialized for tree ensembles. SHAP attributes the difference between a model output and its expected output across input features: `f(x) = E[f(X)] + Σφᵢ`. With SHAP 0.52.0, the multiclass output was normalized from the observed compatibility layout to `(class, observation, feature) = (22, 330, 7)` before aggregating or examining it.

## Global Feature Importance

Mean absolute SHAP values across every class and locked-test observation were:

| Rank | Feature | Mean abs. SHAP |
|---:|---|---:|
| 1 | K | 0.038114 |
| 2 | humidity | 0.034995 |
| 3 | rainfall | 0.027341 |
| 4 | N | 0.023529 |
| 5 | P | 0.021102 |
| 6 | temperature | 0.004623 |
| 7 | ph | 0.001812 |

The jute-class beeswarm in the executed notebook shows the distribution and direction of per-observation attributions. These are patterns the model uses, not agricultural causal effects.

## Comparison With Tree Importance

| Feature | Tree importance | Mean abs. SHAP |
|---|---:|---:|
| K | 0.219283 | 0.038114 |
| humidity | 0.231982 | 0.034995 |
| rainfall | 0.240797 | 0.027341 |
| N | 0.109930 | 0.023529 |
| P | 0.132559 | 0.021102 |
| temperature | 0.046217 | 0.004623 |
| ph | 0.019232 | 0.001812 |

Both measures emphasize K, humidity, and rainfall. Tree importance measures impurity reduction during fitting, while SHAP summarizes attribution magnitude on the evaluated observations, so exact ordering and scale need not match.

## Per-Class Insights

Representative classes were rice, jute, grapes, and mothbeans. Rainfall is largest for rice (0.042321) and jute (0.036590); K is especially prominent for grapes (0.068500); and humidity is largest for mothbeans (0.048698). This shows class-dependent contribution patterns rather than a single universal ranking.

## Local Correct Prediction

A correctly predicted coffee example had `N=84`, `P=27`, `K=29`, temperature `23.322932`, humidity `53.003663`, pH `7.167093`, and rainfall `168.264429`. Its strongest contributions toward coffee were N (`+0.237738`), humidity (`+0.236908`), rainfall (`+0.181817`), and K (`+0.180862`).

## Rice to Jute Error

The sole locked-test error is still `rice → jute`, with `N=91`, `P=35`, `K=38`, temperature `24.897282`, humidity `80.525861`, pH `6.134287`, and rainfall `183.679321`.

For the model's jute output, the strongest positive contributions were rainfall (`+0.173648`), K (`+0.149761`), and N (`+0.081469`). On the rice output for that same observation, humidity (`+0.118079`), K (`+0.112262`), P (`+0.079777`), and rainfall (`+0.070286`) contributed positively, while temperature (`-0.020265`) and pH (`-0.007115`) pushed away. This describes why the frozen model favored jute on this feature combination; it does not establish why the crop is rice in the real world.

## SHAP Limitations

SHAP is model-dependent and non-causal. Another model can attribute the same prediction differently. The EDA finding that P and K are correlated (approximately 0.74) also means their attributions should not be read as uniquely separable real-world importance. The dataset is a benchmark and may not represent field conditions or all crops, regions, and seasons.

## LIME Comparison

LIME fits a simple local surrogate and is mainly a local, model-agnostic explanation technique. SHAP provides a Shapley-based attribution framework and, with TreeExplainer, efficient global and local analysis for this tree ensemble. LIME was intentionally not added because it was not required to answer this frozen-model interpretation question.

## Production Explainability Considerations

Internal SHAP values can help engineers audit model behavior, investigate errors, and monitor changes. A future farmer-facing response should instead give a short, carefully worded summary such as the model-associated key factors, alongside confidence and limitations. It should not expose raw SHAP values or present them as agronomic or causal advice.

## Final Findings

The frozen model primarily relies on K, humidity, rainfall, N, and P. Global SHAP and tree importance broadly agree. The examined rice-to-jute error is principally associated with rainfall, K, and N contributions toward jute. No model changes were made during this stage.
