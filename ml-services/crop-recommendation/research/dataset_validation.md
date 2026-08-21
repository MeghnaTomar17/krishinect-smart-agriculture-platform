# Crop Recommendation Dataset Validation

## File Information

Filename: `crop_recommendation.csv`  
Format: CSV  
Size: 150,034 bytes  
SHA-256: `54a5a6e5408668e668667efc50de2fc867c1b875e0431b4f54dd331b0a109a4e`

## Dataset Dimensions

Rows: 2,200  
Columns: 8

## Schema

| Column | Role | Data Type | Non-null Count |
|---|---|---|---:|
| N | Feature | Numeric; integer-valued | 2,200 |
| P | Feature | Numeric; integer-valued | 2,200 |
| K | Feature | Numeric; integer-valued | 2,200 |
| temperature | Feature | Numeric; decimal-valued | 2,200 |
| humidity | Feature | Numeric; decimal-valued | 2,200 |
| ph | Feature | Numeric; decimal-valued | 2,200 |
| rainfall | Feature | Numeric; decimal-valued | 2,200 |
| label | Target | String | 2,200 |

CSV fields are read as text by the file format; all seven feature fields were successfully interpreted as finite numeric values during read-only validation.

## Expected Schema Comparison

Expected: `N, P, K, temperature, humidity, ph, rainfall, label`  
Actual: `N, P, K, temperature, humidity, ph, rainfall, label`  
Status: **PASS** — exact column names and order match the expected schema.

## Missing Values

| Column | Missing Values |
|---|---:|
| N | 0 |
| P | 0 |
| K | 0 |
| temperature | 0 |
| humidity | 0 |
| ph | 0 |
| rainfall | 0 |
| label | 0 |

## Duplicate Rows

Exact duplicate rows: 0.

## Infinite / Invalid Numeric Values

No `+inf`, `-inf`, or non-numeric values were found in `N`, `P`, `K`, `temperature`, `humidity`, `ph`, or `rainfall`.

## Numerical Summary

| Feature | Count | Min | Max | Mean | Median | Std. Dev. |
|---|---:|---:|---:|---:|---:|---:|
| N | 2,200 | 0 | 140 | 50.551818 | 37 | 36.917334 |
| P | 2,200 | 5 | 145 | 53.362727 | 51 | 32.985883 |
| K | 2,200 | 5 | 205 | 48.149091 | 32 | 50.647931 |
| temperature | 2,200 | 8.825675 | 43.675493 | 25.616244 | 25.598693 | 5.063749 |
| humidity | 2,200 | 14.258040 | 99.981876 | 71.481779 | 80.473146 | 22.263812 |
| ph | 2,200 | 3.504752 | 9.935091 | 6.469480 | 6.425045 | 0.773938 |
| rainfall | 2,200 | 20.211267 | 298.560118 | 103.463655 | 94.867624 | 54.958389 |

## Target Classes

Unique classes: 22  
Minimum class count: 100  
Maximum class count: 100  
Equal representation: Yes

Class names: `rice`, `maize`, `chickpea`, `kidneybeans`, `pigeonpeas`, `mothbeans`, `mungbean`, `blackgram`, `lentil`, `pomegranate`, `banana`, `mango`, `grapes`, `watermelon`, `muskmelon`, `apple`, `orange`, `papaya`, `coconut`, `cotton`, `jute`, `coffee`.

## Class Distribution

Each of the 22 target classes has 100 rows (2,200 total). Equal representation is a distribution fact only; it does not establish dataset quality or suitability.

## Validation Conclusion

**PASS — structural validation.** The file is a CSV with the expected eight-column schema, 2,200 rows, no missing values, no exact duplicate rows, and no invalid or infinite values in the expected numerical features. The raw file SHA-256 hash was identical before and after validation.

This is not a scientific validation, EDA result, or statement that the dataset is production-ready. No raw data was modified, cleaned, transformed, split, or used for model training.
