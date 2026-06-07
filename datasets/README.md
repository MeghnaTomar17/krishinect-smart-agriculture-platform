# Datasets

## Purpose

Staging area for agricultural datasets used by mandi price modules and future ML pipelines.

## Contains

- `raw/` – Unprocessed source data (gitignored large files)
- `processed/` – Cleaned datasets for training (gitignored)
- `.gitkeep` files to preserve directory structure

## Responsibilities

- Document data provenance and licensing
- Version datasets outside git for large binaries

## Future Expansion

- DVC or lakehouse integration, crop disease image datasets, soil/weather feature stores
