"""Server-written prediction history around the existing recommendation routes."""

import pytest

from app.ai_modules.crop_recommendation.client import MLServiceUnavailableError
from app.main import app
from app.routers.recommendations import get_recommendation_service
from app.schemas.recommendation import CropRecommendationResponse
from tests.helpers import square

API = "/api/v1"
INPUT = {"N": 90.0, "P": 42.0, "K": 43.0, "temperature": 20.8, "humidity": 82.0, "ph": 6.5, "rainfall": 202.9}


class FakeService:
    calls = 0
    fail = False

    async def recommend(self, payload):
        FakeService.calls += 1
        if FakeService.fail:
            raise MLServiceUnavailableError("down")
        return CropRecommendationResponse(
            crop="rice",
            confidence=0.91,
            top_predictions=[{"crop": name, "probability": 0.3} for name in ("rice", "jute", "maize")],
            model_version="test-model",
        )


@pytest.fixture
def fake_model():
    FakeService.calls, FakeService.fail = 0, False
    app.dependency_overrides[get_recommendation_service] = FakeService
    yield FakeService
    app.dependency_overrides.pop(get_recommendation_service, None)


@pytest.mark.asyncio
async def test_successful_prediction_is_recorded_with_exact_input(client, farmer_auth, second_farmer_auth, fake_model):
    owner, other = farmer_auth["headers"], second_farmer_auth["headers"]
    field_id = (
        await client.post(f"{API}/fields", json={"name": "Plot", "geometry": square()}, headers=owner)
    ).json()["id"]

    response = await client.post(f"{API}/crop-recommendation?field_id={field_id}", json=INPUT, headers=owner)
    assert response.status_code == 200
    assert response.headers["X-Prediction-History-Status"] == "saved"
    record_id = response.headers["X-Prediction-Record-Id"]

    record = (await client.get(f"{API}/predictions/{record_id}", headers=owner)).json()
    assert record["input_snapshot"] == INPUT
    assert record["result"] == response.json()
    assert record["field_id"] == field_id
    assert record["module_id"] == "M01"
    timeline = (await client.get(f"{API}/fields/{field_id}/timeline", headers=owner)).json()
    assert "prediction" in [item["kind"] for item in timeline["items"]]

    assert (await client.get(f"{API}/predictions/{record_id}", headers=other)).status_code == 404
    assert (await client.get(f"{API}/predictions", headers=other)).json()["total"] == 0
    assert (await client.post(f"{API}/predictions", json={}, headers=owner)).status_code == 405


@pytest.mark.asyncio
async def test_foreign_field_is_rejected_before_the_model_runs(client, farmer_auth, second_farmer_auth, fake_model):
    field_id = (
        await client.post(
            f"{API}/fields", json={"name": "Plot", "geometry": square()}, headers=farmer_auth["headers"]
        )
    ).json()["id"]
    response = await client.post(
        f"{API}/crop-recommendation?field_id={field_id}", json=INPUT, headers=second_farmer_auth["headers"]
    )
    assert response.status_code == 404
    assert fake_model.calls == 0


@pytest.mark.asyncio
async def test_failed_model_call_records_nothing(client, farmer_auth, fake_model):
    headers = farmer_auth["headers"]
    fake_model.fail = True
    response = await client.post(f"{API}/crop-recommendation", json=INPUT, headers=headers)
    assert response.status_code == 503
    assert "X-Prediction-Record-Id" not in response.headers
    assert (await client.get(f"{API}/predictions", headers=headers)).json()["total"] == 0
