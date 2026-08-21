# Crop Recommendation Preprocessing Strategy

## Split Strategy

Use a deterministic 70/15/15 train/validation/test split. With 2,200 observations, this yields 1,540 training rows and 330 rows in each held-out split, providing a dedicated validation set while retaining a final test set.

## Stratification

Both splits are stratified by `label` so every crop class remains represented at approximately its source proportion. This is appropriate even though the source benchmark is perfectly balanced.

## Random State

`RANDOM_STATE = 42` is fixed for reproducible split membership. Deterministic splits make experiments comparable and prevent unexplained changes in validation outcomes.

## Leakage Prevention

Split raw features and labels before fitting learned transformations. Fit `StandardScaler` and `LabelEncoder` on training data only, then use those fitted objects to transform validation and test data. Original DataFrame indices are retained to verify split disjointness.

## Scaling

`StandardScaler` is available through the scaled preprocessing pipeline because the EDA showed large feature-scale differences. It should be evaluated for magnitude-sensitive algorithms, not assumed to be optimal for every model.

## Unscaled Models

An explicit identity pipeline retains the original feature scale for future models such as tree-based algorithms that are generally less scale-sensitive.

## Missing Values

No imputer is included: the validated dataset has no missing values. Revisit this boundary if future data changes.

## Outliers

No outlier removal or clipping is performed. The EDA found that many statistical outliers are associated with specific crop classes.

## Feature Selection

All seven original features are retained. P and K remain despite their correlation; no PCA or automated feature selection is part of this baseline preprocessing foundation.
