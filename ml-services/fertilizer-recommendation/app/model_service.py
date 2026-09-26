"""Checksum-verified, inference-only access to the packaged pipeline."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from app.config import EXPECTED_CLASS_COUNT, EXPECTED_MODEL_SHA256, EXPECTED_RAW_FEATURE_ORDER
from app.schemas import PredictionRequest


class ModelIntegrityError(RuntimeError):
    """Raised when a deployment artifact does not match the finalized package."""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


class FertilizerModelService:
    """Loads one verified pipeline and only serves predict/predict_proba calls."""

    def __init__(self, artifact_path: Path, metadata_path: Path, schema_path: Path) -> None:
        self.artifact_path = artifact_path
        self.metadata_path = metadata_path
        self.schema_path = schema_path
        self.pipeline = None
        self.metadata: dict[str, object] = {}
        self.input_schema: dict[str, object] = {}

    @property
    def loaded(self) -> bool:
        return self.pipeline is not None

    def load(self) -> None:
        if not self.artifact_path.is_file():
            raise ModelIntegrityError("Finalized model artifact is missing.")
        if sha256(self.artifact_path) != EXPECTED_MODEL_SHA256:
            raise ModelIntegrityError("Finalized model checksum verification failed.")
        if not self.metadata_path.is_file() or not self.schema_path.is_file():
            raise ModelIntegrityError("Required package metadata is missing.")

        self.metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))
        self.input_schema = json.loads(self.schema_path.read_text(encoding="utf-8"))
        pipeline = joblib.load(self.artifact_path)
        self._verify_pipeline(pipeline)
        self.pipeline = pipeline

    def _verify_pipeline(self, pipeline: object) -> None:
        if not hasattr(pipeline, "named_steps"):
            raise ModelIntegrityError("Packaged artifact is not a scikit-learn pipeline.")
        if not {"preprocessor", "model"}.issubset(pipeline.named_steps):
            raise ModelIntegrityError("Packaged pipeline is missing required steps.")
        preprocessor = pipeline.named_steps["preprocessor"]
        model = pipeline.named_steps["model"]
        if model.__class__.__name__ != "ExtraTreesClassifier":
            raise ModelIntegrityError("Packaged model is not the finalized Extra Trees classifier.")
        expected_configuration = {"n_estimators": 200, "random_state": 42, "class_weight": None}
        if {key: model.get_params()[key] for key in expected_configuration} != expected_configuration:
            raise ModelIntegrityError("Packaged model configuration differs from the locked final model.")
        if list(preprocessor.feature_names_in_) != list(EXPECTED_RAW_FEATURE_ORDER):
            raise ModelIntegrityError("Packaged raw feature order differs from the deployment contract.")
        if model.n_classes_ != EXPECTED_CLASS_COUNT:
            raise ModelIntegrityError("Packaged class count differs from the deployment contract.")

    def _validate_categories(self, request: PredictionRequest) -> None:
        fields = self.input_schema.get("fields", {})
        for name in ("District_Name", "Soil_color", "Crop"):
            accepted = fields.get(name, {}).get("accepted_values", [])
            value = getattr(request, name)
            if value not in accepted:
                raise ValueError(f"Unsupported {name} value: {value!r}.")

    def predict(self, request: PredictionRequest) -> tuple[str, float]:
        if self.pipeline is None:
            raise RuntimeError("Finalized model is not loaded.")
        self._validate_categories(request)
        row = pd.DataFrame([request.model_dump()], columns=EXPECTED_RAW_FEATURE_ORDER)
        prediction = self.pipeline.predict(row)[0]
        confidence = float(np.max(self.pipeline.predict_proba(row)[0]))
        return str(prediction), confidence

    def model_info(self) -> dict[str, object]:
        if self.pipeline is None:
            raise RuntimeError("Finalized model is not loaded.")
        model = self.pipeline.named_steps["model"]
        return {
            "model_type": model.__class__.__name__,
            "number_of_classes": int(model.n_classes_),
            "expected_input_feature_count": len(EXPECTED_RAW_FEATURE_ORDER),
            "model_configuration": {
                "n_estimators": model.get_params()["n_estimators"],
                "random_state": model.get_params()["random_state"],
                "class_weight": model.get_params()["class_weight"],
            },
            "package_version": str(self.metadata["package_version"]),
        }
