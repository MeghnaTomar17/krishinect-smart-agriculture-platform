"""Portable saving, loading, and validated inference for crop model artifacts."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import joblib
import numpy as np
import pandas as pd

from crop_recommendation.config import PROJECT_ROOT
from crop_recommendation.data.preprocessing import DEFAULT_FEATURE_COLUMNS


ARTIFACT_VERSION = "1.0.0"
DEFAULT_ARTIFACT_DIR = PROJECT_ROOT / "artifacts" / "crop-recommendation"


class PredictionInputError(ValueError):
    """Raised when an inference input does not match the serving contract."""


def sha256_file(path: Path) -> str:
    """Return the SHA-256 digest of a file without loading it into memory."""

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _json_dump(path: Path, data: Mapping[str, Any]) -> None:
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def save_model_artifact(
    model: Any, metadata: Mapping[str, Any], artifact_dir: Path = DEFAULT_ARTIFACT_DIR
) -> Path:
    """Save a fitted estimator plus metadata and a SHA-256 manifest."""

    artifact_dir = Path(artifact_dir)
    artifact_dir.mkdir(parents=True, exist_ok=True)
    model_path = artifact_dir / "model.joblib"
    metadata_path = artifact_dir / "metadata.json"
    manifest_path = artifact_dir / "manifest.json"
    joblib.dump(model, model_path)
    _json_dump(metadata_path, metadata)
    _json_dump(
        manifest_path,
        {
            "artifact_version": metadata.get("model_version", ARTIFACT_VERSION),
            "created_at": metadata["created_at"],
            "files": {
                "model.joblib": {"sha256": sha256_file(model_path)},
                "metadata.json": {"sha256": sha256_file(metadata_path)},
            },
        },
    )
    return artifact_dir


def load_model_metadata(artifact_dir: Path = DEFAULT_ARTIFACT_DIR) -> dict[str, Any]:
    """Load JSON metadata only; validation is performed by ``load_model_artifact``."""

    metadata_path = Path(artifact_dir) / "metadata.json"
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise FileNotFoundError(f"Artifact metadata is missing: {metadata_path}") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"Artifact metadata is not valid JSON: {metadata_path}") from error
    if not isinstance(metadata, dict):
        raise ValueError("Artifact metadata must be a JSON object")
    return metadata


def load_model_artifact(artifact_dir: Path = DEFAULT_ARTIFACT_DIR) -> tuple[Any, dict[str, Any]]:
    """Validate and load a packaged model without reading training data."""

    from crop_recommendation.models.artifact_validation import validate_artifact

    artifact_dir = Path(artifact_dir)
    validate_artifact(artifact_dir)
    return joblib.load(artifact_dir / "model.joblib"), load_model_metadata(artifact_dir)


@dataclass
class CropPredictor:
    """Validated local prediction interface for the packaged model."""

    model: Any
    metadata: Mapping[str, Any]

    @classmethod
    def from_artifact(cls, artifact_dir: Path = DEFAULT_ARTIFACT_DIR) -> "CropPredictor":
        model, metadata = load_model_artifact(artifact_dir)
        return cls(model=model, metadata=metadata)

    @property
    def feature_names(self) -> tuple[str, ...]:
        return tuple(self.metadata["feature_names"])

    def _frame(self, features: Mapping[str, Any] | pd.DataFrame) -> pd.DataFrame:
        expected = self.feature_names
        if isinstance(features, pd.DataFrame):
            if tuple(features.columns) != expected:
                raise PredictionInputError(f"Feature columns must exactly match ordered schema: {expected}")
            frame = features.copy()
        elif isinstance(features, Mapping):
            received = tuple(features.keys())
            if set(received) != set(expected):
                missing = sorted(set(expected) - set(received)); extra = sorted(set(received) - set(expected))
                raise PredictionInputError(f"Feature keys mismatch; missing={missing}, extra={extra}")
            frame = pd.DataFrame([[features[name] for name in expected]], columns=expected)
        else:
            raise PredictionInputError("Features must be a named mapping or pandas DataFrame")
        try:
            numeric = frame.astype(float)
        except (TypeError, ValueError) as error:
            raise PredictionInputError("All feature values must be numeric") from error
        if not np.isfinite(numeric.to_numpy()).all():
            raise PredictionInputError("All feature values must be finite (not NaN or infinity)")
        return numeric

    def predict(self, features: Mapping[str, Any] | pd.DataFrame) -> dict[str, Any]:
        """Return crop name, class id, and probabilities for validated features."""

        frame = self._frame(features)
        crop = str(self.model.predict(frame)[0])
        probabilities = self.model.predict_proba(frame)[0]
        classes = [str(value) for value in self.model.classes_]
        return {
            "crop": crop,
            "class_id": classes.index(crop),
            "probabilities": dict(zip(classes, map(float, probabilities), strict=True)),
        }

    def predict_proba(self, features: Mapping[str, Any] | pd.DataFrame) -> dict[str, float]:
        """Return class probabilities after applying the same validation contract."""

        return self.predict(features)["probabilities"]


EXPECTED_FEATURE_NAMES = tuple(DEFAULT_FEATURE_COLUMNS)
