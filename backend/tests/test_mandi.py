"""Mandi price API tests with deterministic rollback-scoped rows."""

import uuid
from datetime import date, timedelta

import pytest

from app.models.mandi_price import MandiPrice

pytestmark = pytest.mark.asyncio


@pytest.fixture
async def mandi_observations(isolated_test_session, mandi_scope):
    # Demo seed intentionally skips a nonempty table. Never assume that it
    # inserted today's rows on a database containing owner acceptance records.
    crop_id = uuid.UUID(mandi_scope["crop_id"])
    for age, price in [(1, 2150), (0, 2200), (45, 1900)]:
        isolated_test_session.add(MandiPrice(
            crop_id=crop_id, state=mandi_scope["state"],
            district=mandi_scope["district"], mandi_name="Scoped demo market",
            source="demo-seed", unit="quintal", price_min=price-50,
            price_max=price+50, price_modal=price,
            price_date=date.today()-timedelta(days=age),
        ))
    await isolated_test_session.commit()
    return mandi_scope


async def test_mandi_prices_filters_and_pagination(client, mandi_observations):
    scope = mandi_observations
    params = {"state": scope["state"].upper(), "district": scope["district"],
              "crop_id": scope["crop_id"], "page_size": 2}
    first = await client.get("/api/v1/mandi/prices", params=params | {"page": 1})
    second = await client.get("/api/v1/mandi/prices", params=params | {"page": 2})
    assert first.status_code == second.status_code == 200
    a, b = first.json(), second.json()
    assert a["total"] == b["total"] == 3
    assert len(a["items"]) == 2 and len(b["items"]) == 1
    rows = a["items"] + b["items"]
    assert len({item["id"] for item in rows}) == 3
    assert [item["price_modal"] for item in rows] == ["2200.00", "2150.00", "1900.00"]
    assert all(item["state"] == scope["state"] and item["crop_id"] == scope["crop_id"] for item in rows)
    wildcard = await client.get("/api/v1/mandi/prices", params=params | {"state": "%"})
    assert wildcard.status_code == 200 and wildcard.json()["total"] == 0


async def test_mandi_filter_options(client, mandi_observations):
    response = await client.get("/api/v1/mandi/filters")
    assert response.status_code == 200
    data = response.json()
    assert mandi_observations["state"] in data["states"]
    assert mandi_observations["district"] in data["districts"]
    assert mandi_observations["crop_id"] in {category["id"] for category in data["crops"]}


async def test_mandi_history_and_dashboard(client, mandi_observations):
    crop_id = mandi_observations["crop_id"]
    history_response = await client.get(
        "/api/v1/mandi/history",
        params={"crop_id": crop_id, "state": mandi_observations["state"],
                "district": mandi_observations["district"], "days": 30},
    )
    assert history_response.status_code == 200
    history = history_response.json()
    assert history["crop_id"] == crop_id
    assert len(history["points"]) == 2
    assert [point["price_modal"] for point in history["points"]] == ["2150.00", "2200.00"]

    dashboard_response = await client.get(
        "/api/v1/mandi/dashboard",
        params={"state": mandi_observations["state"], "limit": 3},
    )
    assert dashboard_response.status_code == 200
    cards = dashboard_response.json()
    assert len(cards) == 1
    assert (cards[0]["latest_modal"], cards[0]["previous_modal"]) == ("2200.00", "2150.00")
