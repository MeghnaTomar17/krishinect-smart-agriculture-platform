"""Reproduce the frozen final model and write its production artifact."""

from __future__ import annotations

import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier


SERVICE_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = SERVICE_ROOT.parents[1]
sys.path.insert(0, str(SERVICE_ROOT / "src"))

from crop_recommendation.data.preprocessing import DEFAULT_FEATURE_COLUMNS, DEFAULT_RANDOM_STATE, create_splits
from crop_recommendation.models.artifact_validation import validate_artifact
from crop_recommendation.models.packaging import ARTIFACT_VERSION, DEFAULT_ARTIFACT_DIR, save_model_artifact


FROZEN_PARAMETERS = {
    "n_estimators": 300,
    "max_depth": None,
    "min_samples_split": 2,
    "min_samples_leaf": 1,
    "max_features": None,
    "random_state": DEFAULT_RANDOM_STATE,
    "n_jobs": -1,
}
FINAL_TEST_METRICS = {
    "accuracy": 0.996970,
    "macro_precision": 0.997159,
    "macro_recall": 0.996970,
    "macro_f1": 0.996966,
    "weighted_f1": 0.996966,
}


def dataset_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def package_model(artifact_dir: Path = DEFAULT_ARTIFACT_DIR) -> Path:
    """Build and validate the immutable, serving-ready v1.0.0 artifact."""

    raw_path = PROJECT_ROOT / "datasets" / "raw" / "crop_recommendation.csv"
    frame = pd.read_csv(raw_path)
    splits = create_splits(frame, random_state=DEFAULT_RANDOM_STATE)
    X_development = pd.concat([splits.X_train, splits.X_validation])
    y_development = pd.concat([splits.y_train, splits.y_validation])
    if len(X_development) != 1870 or len(splits.X_test) != 330:
        raise RuntimeError("Unexpected split sizes; packaging boundary must remain 1870 development / 330 test")
    model = ExtraTreesClassifier(**FROZEN_PARAMETERS).fit(X_development, y_development)
    class_names = [str(value) for value in model.classes_]
    metadata = {
        "model_name": "crop-recommendation",
        "model_type": "multiclass-classifier",
        "model_version": ARTIFACT_VERSION,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "algorithm": type(model).__name__,
        "feature_names": list(DEFAULT_FEATURE_COLUMNS),
        "feature_count": len(DEFAULT_FEATURE_COLUMNS),
        "class_names": class_names,
        "class_mapping": {str(index): name for index, name in enumerate(class_names)},
        "class_count": len(class_names),
        "training_rows": len(X_development),
        "test_rows": len(splits.X_test),
        "dataset_sha256": dataset_sha256(raw_path),
        "dataset_rows": len(frame),
        "dataset_columns": list(frame.columns),
        "random_state": DEFAULT_RANDOM_STATE,
        "hyperparameters": {key: model.get_params()[key] for key in FROZEN_PARAMETERS},
        "scaling_required": False,
        "training_protocol": "Frozen ExtraTreesClassifier trained on stratified train plus validation development data only (1870 rows).",
        "validation_protocol": "Metrics were calculated once on the locked stratified test set (330 rows); test labels are not used for training.",
        "final_test_metrics": FINAL_TEST_METRICS,
    }
    saved_dir = save_model_artifact(model, metadata, artifact_dir)
    validate_artifact(saved_dir)
    return saved_dir


if __name__ == "__main__":
    artifact = package_model()
    print(f"Packaged frozen Extra Trees model at: {artifact}")
    print("Training rows: 1870; locked test rows: 330; artifact validation: passed")
