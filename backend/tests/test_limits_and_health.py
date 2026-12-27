"""Prediction rate limit and readiness."""

import pytest

from app.routers import rate_limits, recommendations


@pytest.mark.asyncio
async def test_predictions_are_limited_per_account(client, farmer_auth, monkeypatch):
    monkeypatch.setattr(rate_limits, "PREDICTIONS_PER_MINUTE", 2)

    class Service:
        async def recommend(self, _payload):
            return {
                "crop": "rice", "confidence": 0.9, "model_version": "test",
                "top_predictions": [
                    {"crop": "rice", "probability": 0.9},
                    {"crop": "jute", "probability": 0.05},
                    {"crop": "coconut", "probability": 0.02},
                ],
            }

    app = client._transport.app
    app.dependency_overrides[recommendations.get_recommendation_service] = Service
    payload = {"N": 90, "P": 42, "K": 43, "temperature": 25, "humidity": 82, "ph": 6.5, "rainfall": 203}
    try:
        statuses = [
            (await client.post("/api/v1/crop-recommendation", json=payload, headers=farmer_auth["headers"])).status_code
            for _ in range(3)
        ]
    finally:
        app.dependency_overrides.pop(recommendations.get_recommendation_service, None)
    assert statuses[-1] == 429
    assert statuses[0] == 200


@pytest.mark.asyncio
async def test_readiness_reports_a_reachable_database(client):
    response = await client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
