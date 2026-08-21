"""Integrity and metadata validation for the packaged crop model."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib

from crop_recommendation.data.preprocessing import DEFAULT_FEATURE_COLUMNS
from crop_recommendation.models.packaging import sha256_file


class ArtifactValidationError(ValueError):
    """Raised when a serving artifact is incomplete, inconsistent, or modified."""


def validate_artifact(artifact_dir: Path) -> dict[str, Any]:
    """Fail loudly unless files, hashes, estimator, and metadata agree."""

    artifact_dir = Path(artifact_dir)
    model_path = artifact_dir / "model.joblib"
    metadata_path = artifact_dir / "metadata.json"
    manifest_path = artifact_dir / "manifest.json"
    for path in (model_path, metadata_path, manifest_path):
        if not path.is_file():
            raise ArtifactValidationError(f"Required artifact file is missing: {path}")
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ArtifactValidationError(f"Artifact JSON is invalid: {error}") from error
    for filename, path in (("model.joblib", model_path), ("metadata.json", metadata_path)):
        expected = manifest.get("files", {}).get(filename, {}).get("sha256")
        actual = sha256_file(path)
        if not expected or actual != expected:
            raise ArtifactValidationError(f"SHA-256 mismatch for {filename}")
    model = joblib.load(model_path)
    required = {"model_type", "algorithm", "feature_names", "feature_count", "class_names", "class_count", "hyperparameters"}
    missing = sorted(required - set(metadata))
    if missing:
        raise ArtifactValidationError(f"Metadata is missing fields: {missing}")
    features = tuple(metadata["feature_names"])
    if features != tuple(DEFAULT_FEATURE_COLUMNS) or metadata["feature_count"] != len(features):
        raise ArtifactValidationError("Metadata feature schema does not match the production schema")
    classes = [str(value) for value in model.classes_]
    if metadata["class_count"] != len(classes) or metadata["class_names"] != classes:
        raise ArtifactValidationError("Metadata class mapping does not match fitted model")
    if metadata["algorithm"] != type(model).__name__:
        raise ArtifactValidationError("Metadata algorithm does not match fitted model")
    actual_parameters = model.get_params()
    mismatches = {key: value for key, value in metadata["hyperparameters"].items() if actual_parameters.get(key) != value}
    if mismatches:
        raise ArtifactValidationError(f"Metadata hyperparameters do not match fitted model: {mismatches}")
    return metadata
