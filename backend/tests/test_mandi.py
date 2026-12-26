"""Mandi price API tests."""

import pytest

pytestmark = pytest.mark.asyncio


async def test_mandi_prices_filters_and_pagination(client, seeded_db):
    response = await client.get(
        "/api/v1/mandi/prices",
        params={"state": "Maharashtra", "page": 1, "page_size": 2},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert len(data["items"]) <= 2
    assert all(item["state"] == "Maharashtra" for item in data["items"])


async def test_mandi_filter_options(client, seeded_db):
    response = await client.get("/api/v1/mandi/filters")
    assert response.status_code == 200
    data = response.json()
    assert "Maharashtra" in data["states"]
    assert len(data["crops"]) >= 1


async def test_mandi_history_and_dashboard(client, seeded_db):
    _, categories = seeded_db
    wheat = next(category for category in categories if category.slug == "wheat")
    crop_id = str(wheat.id)

    history_response = await client.get(
        "/api/v1/mandi/history",
        params={"crop_id": crop_id, "state": "Maharashtra", "district": "Pune", "days": 30},
    )
    assert history_response.status_code == 200
    history = history_response.json()
    assert history["crop_id"] == crop_id
    assert len(history["points"]) == 2
    assert [point["price_modal"] for point in history["points"]] == ["2150.00", "2200.00"]

    dashboard_response = await client.get(
        "/api/v1/mandi/dashboard",
        params={"state": "Maharashtra", "limit": 3},
    )
    assert dashboard_response.status_code == 200
    cards = dashboard_response.json()
    assert len(cards) >= 1
    assert "latest_modal" in cards[0]
