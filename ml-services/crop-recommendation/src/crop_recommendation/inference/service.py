"""In-memory service around the verified packaged model."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from crop_recommendation.models.packaging import CropPredictor

from .schemas import CropRecommendationRequest, CropRecommendationResponse, TopPrediction


LOGGER = logging.getLogger(__name__)


class ServiceNotReadyError(RuntimeError):
    """Raised when a request reaches a service without a validated model."""


class CropRecommendationService:
    """Load once, then execute deterministic validated predictions in memory."""

    def __init__(self, artifact_dir: Path) -> None:
        self.artifact_dir = Path(artifact_dir)
        self.predictor: CropPredictor | None = None
        self.load_error: Exception | None = None

    @property
    def is_ready(self) -> bool:
        return self.predictor is not None and self.load_error is None

    @property
    def model_version(self) -> str | None:
        return None if self.predictor is None else str(self.predictor.metadata["model_version"])

    def load(self) -> None:
        """Validate and load once at startup; never retrain or read raw data."""

        try:
            self.predictor = CropPredictor.from_artifact(self.artifact_dir)
            self.load_error = None
            LOGGER.info("Crop model artifact validated and loaded", extra={"model_version": self.model_version})
        except Exception as error:
            self.predictor = None
            self.load_error = error
            LOGGER.exception("Crop model artifact failed validation or loading")

    def predict(self, request: CropRecommendationRequest) -> CropRecommendationResponse:
        if not self.is_ready or self.predictor is None:
            raise ServiceNotReadyError("Model artifact is not ready")
        result: dict[str, Any] = self.predictor.predict(request.model_dump())
        top = sorted(result["probabilities"].items(), key=lambda pair: pair[1], reverse=True)[:3]
        crop = str(result["crop"])
        confidence = float(result["probabilities"][crop])
        return CropRecommendationResponse(
            crop=crop,
            confidence=confidence,
            top_predictions=[TopPrediction(crop=name, probability=float(probability)) for name, probability in top],
            model_version=str(self.predictor.metadata["model_version"]),
        )
