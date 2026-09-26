"""GIS farm location tests."""

import pytest

pytestmark = pytest.mark.asyncio

FARM_POINT = {
    "name": "North Field",
    "geojson": {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [77.209, 28.6139]},
        "properties": {},
    },
    "area_hectares": 2.5,
}


async def test_farmer_farm_crud(client, farmer_auth):
    headers = farmer_auth["headers"]

    create_response = await client.post(
        "/api/v1/maps/farms",
        headers=headers,
        json=FARM_POINT,
    )
    assert create_response.status_code == 201
    feature = create_response.json()
    farm_id = feature["properties"]["id"]
    assert feature["geometry"]["type"] == "Point"

    list_response = await client.get("/api/v1/maps/farms", headers=headers)
    assert list_response.status_code == 200
    collection = list_response.json()
    assert collection["type"] == "FeatureCollection"
    assert len(collection["features"]) >= 1

    update_response = await client.put(
        f"/api/v1/maps/farms/{farm_id}",
        headers=headers,
        json={"name": "Updated Field"},
    )
    assert update_response.status_code == 200
    assert update_response.json()["properties"]["name"] == "Updated Field"

    delete_response = await client.delete(f"/api/v1/maps/farms/{farm_id}", headers=headers)
    assert delete_response.status_code == 204


async def test_buyer_cannot_manage_farms(client, buyer_auth, farmer_auth):
    create_response = await client.post(
        "/api/v1/maps/farms",
        headers=farmer_auth["headers"],
        json=FARM_POINT,
    )
    farm_id = create_response.json()["properties"]["id"]

    buyer_list = await client.get("/api/v1/maps/farms", headers=buyer_auth["headers"])
    assert buyer_list.status_code == 403

    buyer_delete = await client.delete(
        f"/api/v1/maps/farms/{farm_id}",
        headers=buyer_auth["headers"],
    )
    assert buyer_delete.status_code == 403


async def test_unauthenticated_cannot_access_maps(client):
    response = await client.get("/api/v1/maps/farms")
    assert response.status_code == 401


async def test_unauthenticated_cannot_send_messages(client):
    response = await client.post(
        "/api/v1/messages",
        json={"body": "Hello", "recipient_id": "00000000-0000-0000-0000-000000000001"},
    )
    assert response.status_code == 401
