from __future__ import annotations

from fastapi.testclient import TestClient

from crop_recommendation.api.app import create_app


SAMPLE = {"N": 91, "P": 35, "K": 38, "temperature": 24.897282, "humidity": 80.525861, "ph": 6.134287, "rainfall": 183.679321}


def client() -> TestClient:
    return TestClient(create_app())


def test_health_and_readiness() -> None:
    with client() as test_client:
        assert test_client.get("/health").json() == {"status": "ok"}
        response = test_client.get("/health/ready")
        assert response.status_code == 200
        assert response.json() == {"status": "ready", "model_version": "1.0.0"}


def test_predict_returns_schema_and_is_deterministic() -> None:
    with client() as test_client:
        first = test_client.post("/predict", json=SAMPLE)
        second = test_client.post("/predict", json=SAMPLE)
    assert first.status_code == second.status_code == 200
    body = first.json()
    assert body == second.json()
    assert 0 <= body["confidence"] <= 1
    assert len(body["top_predictions"]) == 3
    assert body["crop"] == body["top_predictions"][0]["crop"]
    probabilities = [item["probability"] for item in body["top_predictions"]]
    assert probabilities == sorted(probabilities, reverse=True)
    assert body["model_version"] == "1.0.0"


def test_invalid_payloads_are_rejected() -> None:
    with client() as test_client:
        assert test_client.post("/predict", json={key: value for key, value in SAMPLE.items() if key != "rainfall"}).status_code == 422
        assert test_client.post("/predict", json=SAMPLE | {"unexpected": 1}).status_code == 422
        assert test_client.post("/predict", json=SAMPLE | {"N": "91"}).status_code == 422
        assert test_client.post("/predict", content='{"N":NaN,"P":35,"K":38,"temperature":24,"humidity":80,"ph":6,"rainfall":180}', headers={"content-type": "application/json"}).status_code == 422
        assert test_client.post("/predict", content='{"N":Infinity,"P":35,"K":38,"temperature":24,"humidity":80,"ph":6,"rainfall":180}', headers={"content-type": "application/json"}).status_code == 422
