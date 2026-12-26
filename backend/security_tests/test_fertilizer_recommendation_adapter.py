"""Database-independent ML adapter contract tests (moved from the DB-gated suite)."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from app.ai_modules.fertilizer_recommendation.client import (
    FertilizerMLServiceBadResponseError,
    FertilizerMLServiceInputError,
    FertilizerMLServiceUnavailableError,
    FertilizerRecommendationClient,
)

PAYLOAD = {
    "District_Name": "Satara",
    "Soil_color": "Dark Brown",
    "Crop": "Wheat",
    "Nitrogen": 100.0,
    "Phosphorus": 45.0,
    "Potassium": 45.0,
    "pH": 6.5,
    "Rainfall": 500.0,
    "Temperature": 15.0,
}
ML_RESPONSE = {"predicted_fertilizer": "19:19:19 NPK", "confidence": 0.95, "model_version": "1.0.0"}



@pytest.mark.asyncio
async def test_http_client_contract_and_failure_mapping() -> None:
    observed: dict = {}

    async def success_handler(request: httpx.Request) -> httpx.Response:
        observed["path"] = request.url.path
        observed["payload"] = json.loads(request.content)
        return httpx.Response(200, json=ML_RESPONSE)

    client = FertilizerRecommendationClient("http://ml.test", transport=httpx.MockTransport(success_handler))
    result = await client.predict(PAYLOAD)
    assert observed == {"path": "/predict", "payload": PAYLOAD}
    assert result.model_version == "1.0.0"

    async def input_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(422, json={"detail": "unsupported category"})

    with pytest.raises(FertilizerMLServiceInputError):
        await FertilizerRecommendationClient("http://ml.test", transport=httpx.MockTransport(input_handler)).predict(PAYLOAD)

    async def malformed_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"predicted_fertilizer": "Urea"})

    with pytest.raises(FertilizerMLServiceBadResponseError):
        await FertilizerRecommendationClient("http://ml.test", transport=httpx.MockTransport(malformed_handler)).predict(PAYLOAD)

    async def timeout_handler(_: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("simulated timeout")

    with pytest.raises(FertilizerMLServiceUnavailableError):
        await FertilizerRecommendationClient("http://ml.test", transport=httpx.MockTransport(timeout_handler)).predict(PAYLOAD)


def test_backend_adapter_has_no_ml_artifact_dependencies() -> None:
    backend_root = Path(__file__).resolve().parents[1] / "app"
    source = "\n".join(
        (backend_root / relative_path).read_text(encoding="utf-8")
        for relative_path in (
            Path("ai_modules/fertilizer_recommendation/client.py"),
            Path("services/fertilizer_recommendation_service.py"),
            Path("routers/fertilizer_recommendations.py"),
        )
    ).lower()
    for prohibited in ("import joblib", "import sklearn", "extratreesclassifier", "predict_proba", "fit(", "smote", "artifacts/final_model"):
        assert prohibited not in source
