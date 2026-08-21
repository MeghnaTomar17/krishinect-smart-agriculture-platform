from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import ExtraTreesClassifier

from crop_recommendation.models.artifact_validation import ArtifactValidationError, validate_artifact
from crop_recommendation.models.packaging import CropPredictor, PredictionInputError, load_model_artifact, save_model_artifact


FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]


@pytest.fixture()
def artifact(tmp_path: Path) -> tuple[Path, ExtraTreesClassifier, pd.DataFrame]:
    X = pd.DataFrame([[i + offset for offset in range(7)] for i in range(12)], columns=FEATURES)
    y = np.array(["apple", "banana"] * 6)
    model = ExtraTreesClassifier(n_estimators=10, random_state=42, n_jobs=-1).fit(X, y)
    metadata = {
        "model_name": "crop-recommendation", "model_type": "multiclass-classifier", "model_version": "1.0.0",
        "created_at": "2026-08-15T00:00:00+00:00", "algorithm": "ExtraTreesClassifier",
        "feature_names": FEATURES, "feature_count": 7, "class_names": list(model.classes_), "class_count": 2,
        "hyperparameters": {"n_estimators": 10, "random_state": 42, "n_jobs": -1},
    }
    directory = save_model_artifact(model, metadata, tmp_path / "artifact")
    return directory, model, X.iloc[[0]]


def test_round_trip_preserves_prediction_and_probabilities(artifact: tuple[Path, ExtraTreesClassifier, pd.DataFrame]) -> None:
    directory, original, sample = artifact
    loaded, metadata = load_model_artifact(directory)
    assert loaded.predict(sample).tolist() == original.predict(sample).tolist()
    assert loaded.predict_proba(sample).tolist() == original.predict_proba(sample).tolist()
    assert metadata["feature_names"] == FEATURES


def test_manifest_integrity_failure_is_reported(artifact: tuple[Path, ExtraTreesClassifier, pd.DataFrame]) -> None:
    directory, _, _ = artifact
    assert validate_artifact(directory)["algorithm"] == "ExtraTreesClassifier"
    metadata_path = directory / "metadata.json"
    metadata_path.write_text(metadata_path.read_text(encoding="utf-8") + " ", encoding="utf-8")
    with pytest.raises(ArtifactValidationError, match="SHA-256 mismatch"):
        validate_artifact(directory)


def test_prediction_contract_rejects_invalid_values(artifact: tuple[Path, ExtraTreesClassifier, pd.DataFrame]) -> None:
    directory, _, sample = artifact
    predictor = CropPredictor.from_artifact(directory)
    valid = sample.iloc[0].to_dict()
    assert predictor.predict(valid)["crop"] in {"apple", "banana"}
    with pytest.raises(PredictionInputError, match="missing"):
        predictor.predict({key: value for key, value in valid.items() if key != "rainfall"})
    invalid = valid | {"N": float("nan")}
    with pytest.raises(PredictionInputError, match="finite"):
        predictor.predict(invalid)


def test_packaged_metadata_has_required_final_contract() -> None:
    service_root = Path(__file__).resolve().parents[2]
    artifact_dir = service_root / "artifacts" / "crop-recommendation"
    if not artifact_dir.is_dir():
        pytest.skip("Packaged production artifact has not yet been generated")
    metadata = validate_artifact(artifact_dir)
    assert metadata["feature_count"] == len(metadata["feature_names"]) == 7
    assert metadata["class_count"] == len(metadata["class_names"]) == 22
    assert metadata["training_rows"] == 1870 and metadata["test_rows"] == 330
    assert metadata["scaling_required"] is False
    assert metadata["dataset_sha256"] == "54A5A6E5408668E668667EFC50DE2FC867C1B875E0431B4F54DD331B0A109A4E"
