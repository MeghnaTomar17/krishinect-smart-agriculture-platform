# Datasets

## Purpose

Staging area for agricultural datasets used by mandi price modules and future ML pipelines.

## Dataset policy

- `raw/` contains immutable source datasets.
- `processed/` contains reproducible derived datasets.

Document data provenance and licensing, and version large binaries outside Git. Neither directory may contain silently modified source data.

## Future expansion

- DVC or lakehouse integration
- Crop disease image datasets
- Soil and weather feature stores
