"""Immutable deployment configuration for the fertilizer inference service."""

from pathlib import Path


MODULE_ROOT = Path(__file__).resolve().parents[1]
FINAL_MODEL_DIR = MODULE_ROOT / "artifacts" / "final_model"
MODEL_ARTIFACT_PATH = FINAL_MODEL_DIR / "fertilizer_recommendation_pipeline.joblib"
MODEL_METADATA_PATH = FINAL_MODEL_DIR / "model_metadata.json"
INPUT_SCHEMA_PATH = FINAL_MODEL_DIR / "input_schema.json"

EXPECTED_MODEL_SHA256 = "D4B13B0453A3949415948671CEA4E7D888A4FB8B47D8311A39F120C7DB542850"
EXPECTED_RAW_FEATURE_ORDER = (
    "District_Name",
    "Soil_color",
    "Crop",
    "Nitrogen",
    "Phosphorus",
    "Potassium",
    "pH",
    "Rainfall",
    "Temperature",
)
EXPECTED_CLASS_COUNT = 19
