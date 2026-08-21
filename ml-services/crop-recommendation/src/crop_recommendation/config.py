"""Minimal, environment-aware configuration for future ML code."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    """Shared settings without embedding machine-specific values or secrets."""

    environment: str
    project_root: Path
    artifacts_dir: Path
    model_artifact_dir: Path


def get_settings() -> Settings:
    """Return settings derived from environment variables and project-relative paths."""

    artifacts_dir = Path(os.getenv("CROP_RECOMMENDATION_ARTIFACTS_DIR", "artifacts"))
    if not artifacts_dir.is_absolute():
        artifacts_dir = PROJECT_ROOT / artifacts_dir
    model_artifact_dir = Path(os.getenv("CROP_MODEL_ARTIFACT_DIR", str(artifacts_dir / "crop-recommendation")))
    if not model_artifact_dir.is_absolute():
        model_artifact_dir = PROJECT_ROOT / model_artifact_dir
    return Settings(
        environment=os.getenv("CROP_RECOMMENDATION_ENV", "development"),
        project_root=PROJECT_ROOT,
        artifacts_dir=artifacts_dir,
        model_artifact_dir=model_artifact_dir,
    )
