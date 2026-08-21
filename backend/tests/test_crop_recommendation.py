"""Mocked backend integration tests for the external crop ML service."""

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
from app.main import app
from app.routers.recommendations import get_recommendation_service
from app.schemas.recommendation import CropRecommendationResponse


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


class StubRecommendationService:
    def __init__(self, result: dict | Exception) -> None:
        self.result = result
        self.calls = 0

    async def recommend(self, payload):
        self.calls += 1
        if isinstance(self.result, Exception):
            raise self.result
        return CropRecommendationResponse.model_validate(self.result)


@pytest.fixture
def override_service():
    def configure(result: dict | Exception) -> StubRecommendationService:
        service = StubRecommendationService(result)
        app.dependency_overrides[get_recommendation_service] = lambda: service
        return service

    yield configure
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_recommendation_success_preserves_ml_response(client, override_service) -> None:
    service = override_service(ML_RESPONSE)
    response = await client.post("/api/v1/crop-recommendation", json=PAYLOAD)
    assert response.status_code == 200
    assert response.json() == ML_RESPONSE
    assert service.calls == 1


@pytest.mark.asyncio
async def test_invalid_input_is_rejected_before_ml_call(client, override_service) -> None:
    service = override_service(ML_RESPONSE)
    invalid_payloads = [
        {key: value for key, value in PAYLOAD.items() if key != "rainfall"},
        PAYLOAD | {"extra": 1},
        PAYLOAD | {"N": "90"},
    ]
    for payload in invalid_payloads:
        assert (await client.post("/api/v1/crop-recommendation", json=payload)).status_code == 422
    nan_response = await client.post(
        "/api/v1/crop-recommendation",
        content='{"N":NaN,"P":42,"K":43,"temperature":25,"humidity":82,"ph":6,"rainfall":203}',
        headers={"content-type": "application/json"},
    )
    infinity_response = await client.post(
        "/api/v1/crop-recommendation",
        content='{"N":Infinity,"P":42,"K":43,"temperature":25,"humidity":82,"ph":6,"rainfall":203}',
        headers={"content-type": "application/json"},
    )
    assert nan_response.status_code == infinity_response.status_code == 422
    assert service.calls == 0


@pytest.mark.asyncio
async def test_upstream_failures_are_translated(client, override_service) -> None:
    override_service(MLServiceUnavailableError("internal timeout"))
    unavailable = await client.post("/api/v1/crop-recommendation", json=PAYLOAD)
    assert unavailable.status_code == 503
    assert "timeout" not in unavailable.text
    override_service(MLServiceBadResponseError("bad payload"))
    bad_gateway = await client.post("/api/v1/crop-recommendation", json=PAYLOAD)
    assert bad_gateway.status_code == 502
    assert "bad payload" not in bad_gateway.text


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
