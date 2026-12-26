# Plant Disease Detection

## Objective

Explore and validate candidate plant leaf image datasets for disease classification. This module is an independent research workspace; it is not connected to the KrishiNect backend or frontend.

## Development status

**Module 03 — Stage 3A complete:** workspace and isolated image exploration environment established. **Current next stage: Image Data Exploration.** Dataset choice is preliminary; no dataset has been approved or downloaded.

## Workspace

```text
data/raw/        Local source datasets (ignored by Git)
data/processed/  Large derived datasets (ignored by Git)
data/metadata/   Lightweight dataset manifests and metadata
notebooks/       Image data exploration notebooks
src/             Reusable research code
artifacts/       Model and other large artifacts (ignored by Git)
experiments/     Local experiment outputs (ignored by Git)
reports/         Lightweight reports\ntests/          Module checks
```

## Environment setup (Windows PowerShell)

From this directory:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The checked-in `requirements.txt` pins the resolved environment; `requirements.in` lists the direct Stage 3 exploration dependencies. PyTorch and Torchvision are intentionally not installed in Stage 3A. Their CPU or CUDA build should be selected after GPU/driver compatibility is verified and before model development.

## Framework

PyTorch is selected for the later deep learning stages. The project intends to build a custom CNN before comparing pretrained architectures. No model has been implemented or trained in this stage.

## Preliminary dataset candidates

| Candidate | Intended use | Status |
|---|---|---|
| PlantVillage | Primary training candidate | Preliminary; not approved or downloaded |
| PlantDoc | External field-image evaluation candidate | Preliminary; not approved or downloaded |
| ICAR Rice & Maize | Indian agricultural data candidate | Preliminary; not approved or downloaded |
| Cassava | Optional benchmark | Preliminary; not approved or downloaded |

Licensing, class coverage, image quality, provenance, leakage risk, and suitability remain to be assessed during exploration before any dataset is selected.

## Limitations

- No dataset has been approved or downloaded.
- This setup does not establish CUDA availability; see the Stage 3A environment inspection results recorded in the project handoff.
- Controlled-image results may not represent field conditions, crops, devices, or regions not included in the data.
- Outputs are research results and are not diagnoses or agronomic advice.

## Next planned stage

Stage 3B — Image Data Exploration: review candidate dataset documentation and permissions, acquire an approved dataset only after selection, then inventory classes, image dimensions, corruption, duplicates, provenance, and train/validation/test leakage. No preprocessing or model training is part of Stage 3A.
