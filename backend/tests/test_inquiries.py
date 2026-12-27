"""Two-account marketplace flow: publish, discover, inquire, respond."""

import uuid

import pytest
from sqlalchemy import select

from app.models.notification import Notification
from tests.helpers import collect_paginated

API = "/api/v1"


async def _listing(client, farmer_auth, **overrides):
    payload = {
        "category_id": farmer_auth["category_id"],
        "title": "Fresh wheat",
        "price_per_unit": "2200",
        "quantity": "50",
        "unit": "quintal",
        "status": "active",
    } | overrides
    response = await client.post(f"{API}/crops/listings", json=payload, headers=farmer_auth["headers"])
    assert response.status_code == 201, response.text
    return response.json()


def _key(headers):
    return headers | {"Idempotency-Key": uuid.uuid4().hex}


@pytest.mark.asyncio
async def test_inquiry_lifecycle_and_notifications(client, farmer_auth, buyer_auth, second_farmer_auth, isolated_test_session):
    farmer, buyer = farmer_auth["headers"], buyer_auth["headers"]
    listing = await _listing(client, farmer_auth)
    body = {"listing_id": listing["id"], "quantity": "10", "note": "Can collect Friday"}
    headers = _key(buyer)

    created = await client.post(f"{API}/inquiries", json=body, headers=headers)
    assert created.status_code == 201, created.text
    retried = await client.post(f"{API}/inquiries", json=body, headers=headers)
    assert retried.status_code == 200
    assert retried.json()["id"] == created.json()["id"]
    changed = await client.post(f"{API}/inquiries", json=body | {"quantity": "11"}, headers=headers)
    assert changed.status_code == 409
    farmer_profile = await client.get(f"{API}/users/me", headers=farmer)
    assert farmer_profile.status_code == 200
    recipients = (await isolated_test_session.scalars(
        select(Notification.user_id).where(
            Notification.type == "inquiry.created",
            Notification.payload["inquiry_id"].astext == created.json()["id"],
        )
    )).all()
    assert [str(recipient) for recipient in recipients] == [farmer_profile.json()["id"]]

    url = f"{API}/inquiries/{created.json()['id']}"
    outsider = second_farmer_auth["headers"]
    assert (await client.get(url, headers=outsider)).status_code == 404
    assert (await client.get(f"{API}/inquiries", headers=outsider)).json()["total"] == 0
    assert (await client.post(f"{url}/respond", json={"message": "hi"}, headers=outsider)).status_code == 404
    assert (await client.post(f"{url}/respond", json={"message": "hi"}, headers=buyer)).status_code == 403

    assert (await client.get(f"{API}/inquiries", headers=farmer)).json()["total"] == 1
    responded = await client.post(f"{url}/respond", json={"message": "Available"}, headers=farmer)
    assert responded.json()["status"] == "responded"
    assert (await client.post(f"{url}/respond", json={"message": "x"}, headers=farmer)).status_code == 409
    assert (await client.post(f"{url}/close", headers=buyer)).json()["status"] == "closed"
    assert (await client.post(f"{url}/withdraw", headers=buyer)).status_code == 409
    types = [item["type"] for item in (await client.get(f"{API}/notifications", headers=buyer)).json()]
    assert "inquiry.responded" in types


@pytest.mark.asyncio
async def test_inquiry_rejects_unlisted_and_oversized_requests(client, farmer_auth, buyer_auth):
    buyer = buyer_auth["headers"]
    draft = await _listing(client, farmer_auth, status="draft")
    active = await _listing(client, farmer_auth)
    hidden = await client.post(f"{API}/inquiries", json={"listing_id": draft["id"], "quantity": "1"}, headers=_key(buyer))
    assert hidden.status_code == 404
    large = await client.post(f"{API}/inquiries", json={"listing_id": active["id"], "quantity": "51"}, headers=_key(buyer))
    assert large.status_code == 422
    no_key = await client.post(f"{API}/inquiries", json={"listing_id": active["id"], "quantity": "1"}, headers=buyer)
    assert no_key.status_code == 422
    wrong_role = await client.post(
        f"{API}/inquiries", json={"listing_id": active["id"], "quantity": "1"}, headers=_key(farmer_auth["headers"])
    )
    assert wrong_role.status_code == 403


@pytest.mark.asyncio
async def test_radius_search_uses_coarse_public_location(client, farmer_auth, buyer_auth, second_farmer_auth, marketplace_category_id):
    owner = farmer_auth | {"category_id": marketplace_category_id}
    other = second_farmer_auth | {"category_id": marketplace_category_id}
    # Simulate a persistent acceptance listing outside this test's catalogue scope.
    # It is closer than the other seller's scoped listing, so both radius filtering
    # and global ordering must handle it correctly.
    wheat_category_id = str(next(category.id for category in farmer_auth["categories"] if category.slug == "wheat"))
    background = await _listing(
        client, other, category_id=wheat_category_id, title="Background marketplace wheat",
        public_latitude=18.56, public_longitude=73.86,
    )
    # Older listing from another seller, located inside the requested radius.
    # It must be included rather than treating public discovery as owner-scoped.
    existing = await _listing(client, other, title="Other seller wheat", public_latitude=18.60, public_longitude=73.86)
    near = await _listing(client, owner, public_latitude=18.52043, public_longitude=73.85674)
    far = await _listing(client, owner, title="Far wheat", public_latitude=19.99745, public_longitude=73.78980)
    no_location = await _listing(client, owner, title="No location")
    assert (near["public_latitude"], near["public_longitude"]) == (18.52, 73.86)

    url = f"{API}/crops/listings"
    origin = {"latitude": 18.52, "longitude": 73.86, "sort_by": "distance", "sort_order": "asc"}
    scope = {"category_id": marketplace_category_id}
    in_radius = [near["id"], existing["id"]]
    expected = in_radius + [far["id"], no_location["id"]]

    found = await collect_paginated(client, url, params=origin | scope | {"radius_km": 20})
    assert [item["id"] for item in found] == in_radius
    assert found[0]["distance_km"] == 0.0
    assert 0 < found[1]["distance_km"] < 20
    ordered = await collect_paginated(client, url, params=origin | scope)
    assert [item["id"] for item in ordered] == expected
    assert ordered[2]["distance_km"] > 20
    assert ordered[3]["distance_km"] is None

    # The unfiltered marketplace still returns our fixtures in the same relative
    # order regardless of any other legitimate listings in the owner's database.
    global_found = await collect_paginated(client, url, params=origin | {"radius_km": 20})
    global_ordered = await collect_paginated(client, url, params=origin, headers=buyer_auth["headers"])
    global_expected = [near["id"], background["id"], existing["id"], far["id"], no_location["id"]]
    assert [item["id"] for item in global_found if item["id"] in global_expected] == global_expected[:3]
    assert [item["id"] for item in global_ordered if item["id"] in global_expected] == global_expected
    assert (await client.get(f"{API}/crops/listings?radius_km=5")).status_code == 422


@pytest.mark.asyncio
async def test_favorites_are_private_to_the_buyer(client, farmer_auth, buyer_auth):
    listing = await _listing(client, farmer_auth)
    buyer = buyer_auth["headers"]
    for _ in range(2):
        assert (await client.put(f"{API}/favorites/{listing['id']}", headers=buyer)).status_code == 204
    assert (await client.get(f"{API}/favorites", headers=buyer)).json()["total"] == 1
    assert (await client.get(f"{API}/favorites", headers=farmer_auth["headers"])).status_code == 403
    assert (await client.delete(f"{API}/favorites/{listing['id']}", headers=buyer)).status_code == 204
    assert (await client.get(f"{API}/favorites", headers=buyer)).json()["total"] == 0
