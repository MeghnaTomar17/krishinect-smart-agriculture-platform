# Crop Recommendation

## Purpose
HTTP adapter for the standalone packaged Crop Recommendation ML service.

## Contains
__init__.py, client.py placeholders.

## Responsibilities
Forward backend requests to the ML service without importing sklearn, joblib, model artifacts, datasets, or notebooks.

## Future Expansion
The backend owns request validation and error translation; the ML service owns model inference.
