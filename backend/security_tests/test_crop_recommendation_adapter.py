"""Database-independent ML adapter contract tests (moved from the DB-gated suite)."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from app.ai_modules.crop_recommendation.client import (
    CropRecommendationClient,
    MLServiceBadResponseError,
    MLServiceUnavailableError,
)

PAYLOAD = {"N": 90, "P": 42, "K": 43, "temperature": 25.6, "humidity": 82.0, "ph": 6.5, "rainfall": 203.0}
ML_RESPONSE = {
    "crop": "rice",
    "confidence": 0.98,
    "top_predictions": [
        {"crop": "rice", "probability": 0.98},
        {"crop": "jute", "probability": 0.01},
        {"crop": "coconut", "probability": 0.003},
    ],
    "model_version": "1.0.0",
}



@pytest.mark.asyncio
async def test_http_client_maps_exact_payload_and_handles_bad_upstream() -> None:
    observed: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        observed["path"] = request.url.path
        observed["payload"] = json.loads(request.content)
        return httpx.Response(200, json=ML_RESPONSE)

    client = CropRecommendationClient("http://ml.test", transport=httpx.MockTransport(handler))
    result = await client.predict(PAYLOAD)
    assert observed == {"path": "/predict", "payload": PAYLOAD}
    assert result.model_version == "1.0.0"

    async def fail_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"detail": "internal"})

    failing_client = CropRecommendationClient("http://ml.test", transport=httpx.MockTransport(fail_handler))
    with pytest.raises(MLServiceBadResponseError):
        await failing_client.predict(PAYLOAD)

    async def malformed_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"crop": "rice"})

    malformed_client = CropRecommendationClient("http://ml.test", transport=httpx.MockTransport(malformed_handler))
    with pytest.raises(MLServiceBadResponseError):
        await malformed_client.predict(PAYLOAD)

    async def timeout_handler(_: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("simulated timeout")

    timeout_client = CropRecommendationClient("http://ml.test", transport=httpx.MockTransport(timeout_handler))
    with pytest.raises(MLServiceUnavailableError):
        await timeout_client.predict(PAYLOAD)


def test_backend_adapter_does_not_contain_ml_artifact_dependencies() -> None:
    backend_root = Path(__file__).resolve().parents[1] / "app"
    source = "\n".join(
        (backend_root / path).read_text(encoding="utf-8")
        for path in (
            Path("ai_modules/crop_recommendation/client.py"),
            Path("services/crop_recommendation_service.py"),
            Path("routers/recommendations.py"),
        )
    ).lower()
    for prohibited in ("import sklearn", "import joblib", "model.joblib", "datasets/raw"):
        assert prohibited not in source
