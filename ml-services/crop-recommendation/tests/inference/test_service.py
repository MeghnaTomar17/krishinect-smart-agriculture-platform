from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from crop_recommendation.inference.schemas import CropRecommendationRequest
from crop_recommendation.inference.service import CropRecommendationService


SERVICE_ROOT = Path(__file__).resolve().parents[2]
ARTIFACT_DIR = SERVICE_ROOT / "artifacts" / "crop-recommendation"
SAMPLE = {"N": 91, "P": 35, "K": 38, "temperature": 24.897282, "humidity": 80.525861, "ph": 6.134287, "rainfall": 183.679321}


def test_service_loads_artifact_without_raw_csv_access(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pd, "read_csv", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("raw data must not be read")))
    service = CropRecommendationService(ARTIFACT_DIR)
    service.load()
    assert service.is_ready
    assert service.model_version == "1.0.0"


def test_service_prediction_is_deterministic_and_top_three_sorted() -> None:
    service = CropRecommendationService(ARTIFACT_DIR)
    service.load()
    first = service.predict(CropRecommendationRequest(**SAMPLE))
    second = service.predict(CropRecommendationRequest(**SAMPLE))
    assert first == second
    assert len(first.top_predictions) == 3
    assert [item.probability for item in first.top_predictions] == sorted((item.probability for item in first.top_predictions), reverse=True)
    assert first.crop == first.top_predictions[0].crop
    assert first.confidence == first.top_predictions[0].probability
