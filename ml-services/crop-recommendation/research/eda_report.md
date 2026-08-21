# Crop Recommendation EDA Report

## Dataset Overview

The immutable `datasets/raw/crop_recommendation.csv` dataset contains 2,200 rows, eight columns, seven numerical inputs, and the `label` target. The observed columns exactly match the expected schema.

## Data Quality

All seven inputs were loaded as numeric values and `label` as a string. The executed EDA found no missing values, duplicate rows, NaN values, or positive/negative infinite values. This establishes structural cleanliness, not scientific validity or production readiness.

## Target Distribution

There are 22 crop classes, each with exactly 100 records (4.55% of the dataset). The benchmark is perfectly balanced, although this does not represent real-world crop frequencies. Future splits and cross-validation should still be stratified.

## Feature Distribution Findings

K is the most right-skewed feature (skew 2.38; range 5–205). P (skew 1.01; range 5–145) and rainfall (skew 0.97; range 20.21–298.56) are also right-skewed. Humidity is left-skewed (-1.09; mean 71.48 and median 80.47). Temperature (0.18) and pH (0.28) are comparatively close to symmetric. pH has the smallest range (6.43), while rainfall has the largest (278.35).

## Outlier Findings

IQR outliers are statistical observations only, not established errors.

| Feature | Q1 | Q3 | IQR | Lower fence | Upper fence | Count | Percentage |
|---|---:|---:|---:|---:|---:|---:|---:|
| N | 21.00 | 84.25 | 63.25 | -73.88 | 179.13 | 0 | 0.00% |
| P | 28.00 | 68.00 | 40.00 | -32.00 | 128.00 | 138 | 6.27% |
| K | 20.00 | 49.00 | 29.00 | -23.50 | 92.50 | 200 | 9.09% |
| temperature | 22.77 | 28.56 | 5.79 | 14.08 | 37.25 | 86 | 3.91% |
| humidity | 60.26 | 89.95 | 29.69 | 15.73 | 134.48 | 30 | 1.36% |
| ph | 5.97 | 6.92 | 0.95 | 4.54 | 8.35 | 57 | 2.59% |
| rainfall | 64.55 | 124.27 | 59.72 | -25.02 | 213.84 | 100 | 4.55% |

Outliers are concentrated in particular labels: all K outliers are grapes or apple; rainfall outliers occur in rice, papaya, or coconut; humidity outliers occur in chickpea. This is evidence against blindly removing them.

## Correlation Findings

P–K is the strongest Pearson association at 0.74, a strong positive relationship. The next-largest absolute association is N–P at -0.23; all remaining pairwise correlations are modest. Correlation is not causation, does not prove redundancy, and misses nonlinear relationships. The P–K relationship should be monitored for linear models rather than used to remove either feature.

## Class Separability

Crop-wise distributions are strongly structured for K, humidity, P, and rainfall. Class mean K spans 10.01 (orange) to 200.11 (grapes); P spans 16.55 (orange) to 134.22 (apple); humidity spans 16.86 (chickpea) to 94.84 (coconut); and rainfall spans 24.69 (muskmelon) to 236.18 (rice). A descriptive between-to-within class variance proxy is highest for K (262.63), humidity (29.93), and P (18.18), while temperature (0.99) and pH (0.58) have greater overlap by that proxy.

The crop-wise plots and scatter views show distinct crop-associated regions as well as overlap in individual two-feature projections. The class-conditional distributions appear highly structured and may explain very high performance by conventional classifiers on this benchmark; this is a modeling hypothesis, not evidence of leakage.

## Key EDA Insights

- Feature scales differ substantially, from a 6.43 pH range to a 278.35 rainfall range.
- Global IQR outliers frequently correspond to crop-associated values.
- K, humidity, P, and rainfall appear especially discriminative in descriptive analysis.
- Perfect class balance simplifies benchmark comparison but does not establish field representativeness.

## Modeling Implications

Test scaled and unscaled KNN, SVM, and Logistic Regression variants because they are sensitive to feature magnitude; contrast them with tree-based models, which are generally less scale-sensitive. Preserve all observations in the initial benchmark, retain P and K while monitoring linear-model stability, and use stratified splits/folds. No preprocessing decision or model selection has been made.

## Questions for the Modeling Stage

1. Does scaling improve KNN and Logistic Regression?
2. How does a linear baseline compare with a Decision Tree and nonlinear ensembles?
3. Are tree-based models robust to the observed statistical outliers?
4. Which crop classes are confused in held-out and stratified-fold evaluation?
5. Does the apparent class structure translate into stable, very high validation/test performance?
