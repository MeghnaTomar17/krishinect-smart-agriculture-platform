"""Mocked backend integration tests for the external fertilizer ML service."""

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
from app.main import app
from app.routers.fertilizer_recommendations import get_fertilizer_recommendation_service
from app.schemas.fertilizer_recommendation import FertilizerRecommendationResponse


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


class StubFertilizerRecommendationService:
    def __init__(self, result: dict | Exception) -> None:
        self.result = result
        self.calls = 0
        self.payloads: list[dict] = []

    async def recommend(self, payload):
        self.calls += 1
        self.payloads.append(payload.model_dump())
        if isinstance(self.result, Exception):
            raise self.result
        return FertilizerRecommendationResponse.model_validate(self.result)


@pytest.fixture
def override_fertilizer_service():
    def configure(result: dict | Exception) -> StubFertilizerRecommendationService:
        service = StubFertilizerRecommendationService(result)
        app.dependency_overrides[get_fertilizer_recommendation_service] = lambda: service
        return service

    yield configure
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_valid_request_preserves_response_and_payload(client, override_fertilizer_service) -> None:
    service = override_fertilizer_service(ML_RESPONSE)
    response = await client.post("/api/v1/fertilizer-recommendation", json=PAYLOAD)
    assert response.status_code == 200
    assert response.json() == ML_RESPONSE
    assert service.calls == 1
    assert service.payloads == [PAYLOAD]
    assert "Link" not in service.payloads[0] and "Fertilizer" not in service.payloads[0]


@pytest.mark.asyncio
async def test_invalid_request_is_rejected_before_ml_call(client, override_fertilizer_service) -> None:
    service = override_fertilizer_service(ML_RESPONSE)
    invalid_payloads = [
        {key: value for key, value in PAYLOAD.items() if key != "Crop"},
        PAYLOAD | {"extra": 1},
        PAYLOAD | {"Link": "not accepted"},
        PAYLOAD | {"Fertilizer": "not accepted"},
        PAYLOAD | {"Nitrogen": "100"},
    ]
    for payload in invalid_payloads:
        assert (await client.post("/api/v1/fertilizer-recommendation", json=payload)).status_code == 422
    for non_finite in ("NaN", "Infinity"):
        payload = PAYLOAD | {"Nitrogen": non_finite}
        assert (await client.post("/api/v1/fertilizer-recommendation", json=payload)).status_code == 422
    assert service.calls == 0


@pytest.mark.asyncio
async def test_upstream_input_timeout_bad_response_and_unexpected_errors(client, override_fertilizer_service) -> None:
    override_fertilizer_service(FertilizerMLServiceInputError("unsupported category"))
    assert (await client.post("/api/v1/fertilizer-recommendation", json=PAYLOAD)).status_code == 422

    override_fertilizer_service(FertilizerMLServiceUnavailableError("internal timeout"))
    unavailable = await client.post("/api/v1/fertilizer-recommendation", json=PAYLOAD)
    assert unavailable.status_code == 503
    assert "timeout" not in unavailable.text

    override_fertilizer_service(FertilizerMLServiceBadResponseError("bad payload"))
    bad_gateway = await client.post("/api/v1/fertilizer-recommendation", json=PAYLOAD)
    assert bad_gateway.status_code == 502
    assert "bad payload" not in bad_gateway.text

    override_fertilizer_service(RuntimeError("unexpected"))
    unexpected = await client.post("/api/v1/fertilizer-recommendation", json=PAYLOAD)
    assert unexpected.status_code == 500
    assert "unexpected" not in unexpected.text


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
