"""Farm and field ownership, area, revision and archive behaviour on PostGIS."""

import math
import uuid

import pytest
from sqlalchemy import text

from tests.helpers import square

API = "/api/v1"


async def _create_field(client, headers, **overrides):
    payload = {"name": "North plot", "geometry": square()} | overrides
    response = await client.post(f"{API}/fields", json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def _expected_square_area(lat: float, size: float) -> float:
    """WGS84 ellipsoidal area of a small lon/lat cell, computed without PostGIS."""

    a, e2 = 6_378_137.0, 6.694379990141e-3
    phi = math.radians(lat + size / 2)
    w = math.sqrt(1 - e2 * math.sin(phi) ** 2)
    north = a * (1 - e2) / w**3 * math.radians(size)
    east = a / w * math.cos(phi) * math.radians(size)
    return north * east


@pytest.mark.asyncio
async def test_boundary_area_is_server_derived_and_within_tolerance(client, farmer_auth):
    field = await _create_field(client, farmer_auth["headers"])
    assert field["area_source"] == "boundary"
    assert field["revision"] == 1
    assert field["area_sq_m"] == pytest.approx(_expected_square_area(23.0, 0.001), rel=0.005)
    assert field["area_hectares"] == pytest.approx(field["area_sq_m"] / 10_000)


@pytest.mark.asyncio
async def test_point_field_has_no_mapped_area(client, farmer_auth):
    field = await _create_field(
        client, farmer_auth["headers"], geometry={"type": "Point", "coordinates": [77.0, 23.0]}, area_hectares=2
    )
    assert field["area_sq_m"] is None
    assert field["area_hectares"] == 2
    assert field["area_source"] == "manual"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "geometry",
    [
        {"type": "Polygon", "coordinates": [[[77, 23], [77.001, 23.001], [77.001, 23], [77, 23.001], [77, 23]]]},
        {"type": "Polygon", "coordinates": [[[77, 23], [77.001, 23], [77.001, 23.001], [77, 23.001]]]},
        {"type": "Polygon", "coordinates": [[[277, 23], [277.001, 23], [277.001, 23.001], [277, 23]]]},
        square(size=0.000001),
    ],
    ids=["self-intersecting", "unclosed", "out-of-range", "near-zero-area"],
)
async def test_invalid_boundaries_write_nothing(client, farmer_auth, geometry):
    headers = farmer_auth["headers"]
    response = await client.post(f"{API}/fields", json={"name": "Bad", "geometry": geometry}, headers=headers)
    assert response.status_code == 422
    assert (await client.get(f"{API}/fields", headers=headers)).json()["total"] == 0


@pytest.mark.asyncio
async def test_revisions_and_stale_edit(client, farmer_auth):
    headers = farmer_auth["headers"]
    field = await _create_field(client, headers)
    url = f"{API}/fields/{field['id']}"

    renamed = await client.patch(url, json={"revision": 1, "name": "East plot"}, headers=headers)
    assert renamed.status_code == 200
    assert renamed.json()["revision"] == 1

    reshaped = await client.patch(url, json={"revision": 1, "geometry": square(size=0.002)}, headers=headers)
    assert reshaped.status_code == 200
    assert reshaped.json()["revision"] == 2

    stale = await client.patch(url, json={"revision": 1, "geometry": square(size=0.003)}, headers=headers)
    assert stale.status_code == 409
    assert stale.json()["detail"] == "Field was changed elsewhere. Reload and try again"
    assert (await client.get(url, headers=headers)).json()["area_sq_m"] == reshaped.json()["area_sq_m"]

    revisions = (await client.get(f"{url}/revisions", headers=headers)).json()
    assert [item["revision"] for item in revisions["items"]] == [2, 1]
    assert revisions["items"][1]["area_sq_m"] == field["area_sq_m"]


@pytest.mark.asyncio
async def test_archive_hides_everywhere_and_restore_returns(client, farmer_auth):
    headers = farmer_auth["headers"]
    field = await _create_field(client, headers)
    field_id = field["id"]
    assert (await client.delete(f"{API}/maps/farms/{field_id}", headers=headers)).status_code == 204

    assert (await client.get(f"{API}/fields", headers=headers)).json()["total"] == 0
    assert (await client.get(f"{API}/maps/farms/page", headers=headers)).json()["total"] == 0
    assert (await client.get(f"{API}/maps/farms", headers=headers)).json()["features"] == []
    nearby = await client.get(f"{API}/maps/farms/nearby?latitude=23&longitude=77", headers=headers)
    assert nearby.json()["features"] == []
    assert (await client.get(f"{API}/maps/farms/{field_id}", headers=headers)).status_code == 404
    assert (await client.get(f"{API}/weather/farms/{field_id}", headers=headers)).status_code == 404
    stats = (await client.get(f"{API}/analytics/farmer", headers=headers)).json()
    assert stats["farm_count"] == 0

    archived = await client.get(f"{API}/fields/{field_id}", headers=headers)
    assert archived.status_code == 200
    assert archived.json()["archived_at"] is not None
    edit = await client.patch(f"{API}/fields/{field_id}", json={"revision": 1, "name": "No"}, headers=headers)
    assert edit.status_code == 409
    assert edit.json()["detail"] == "Field is archived"

    assert (await client.post(f"{API}/fields/{field_id}/restore", headers=headers)).status_code == 200
    assert (await client.get(f"{API}/maps/farms/page", headers=headers)).json()["total"] == 1


@pytest.mark.asyncio
async def test_farm_grouping_and_archive_rules(client, farmer_auth):
    headers = farmer_auth["headers"]
    created = await client.post(
        f"{API}/farms",
        json={"name": "River farm", "locality": "Sehore", "location": {"type": "Point", "coordinates": [77, 23]}},
        headers=headers,
    )
    assert created.status_code == 201
    farm_id = created.json()["id"]
    field = await _create_field(client, headers, farm_id=farm_id)
    assert (await client.get(f"{API}/farms/{farm_id}", headers=headers)).json()["field_count"] == 1

    blocked = await client.post(f"{API}/farms/{farm_id}/archive", headers=headers)
    assert blocked.status_code == 409
    assert blocked.json()["detail"] == "Farm has active fields"

    moved = await client.patch(f"{API}/fields/{field['id']}", json={"revision": 1, "farm_id": None}, headers=headers)
    assert moved.json()["farm_id"] is None
    assert (await client.post(f"{API}/farms/{farm_id}/archive", headers=headers)).status_code == 200
    assert (await client.get(f"{API}/farms", headers=headers)).json()["total"] == 0
    reassign = await client.patch(
        f"{API}/fields/{field['id']}", json={"revision": 1, "farm_id": farm_id}, headers=headers
    )
    assert reassign.status_code == 409


@pytest.mark.asyncio
async def test_other_farmer_cannot_reach_anything(client, farmer_auth, second_farmer_auth, buyer_auth):
    owner, other = farmer_auth["headers"], second_farmer_auth["headers"]
    farm_id = (await client.post(f"{API}/farms", json={"name": "Mine"}, headers=owner)).json()["id"]
    field_id = (await _create_field(client, owner, farm_id=farm_id))["id"]

    attempts = [
        client.get(f"{API}/farms/{farm_id}", headers=other),
        client.patch(f"{API}/farms/{farm_id}", json={"name": "Theirs"}, headers=other),
        client.post(f"{API}/farms/{farm_id}/archive", headers=other),
        client.get(f"{API}/fields?farm_id={farm_id}", headers=other),
        client.post(f"{API}/fields", json={"name": "x", "farm_id": farm_id, "geometry": square()}, headers=other),
        client.get(f"{API}/fields/{field_id}", headers=other),
        client.patch(f"{API}/fields/{field_id}", json={"revision": 1, "name": "x"}, headers=other),
        client.post(f"{API}/fields/{field_id}/archive", headers=other),
        client.post(f"{API}/fields/{field_id}/restore", headers=other),
        client.get(f"{API}/fields/{field_id}/revisions", headers=other),
        client.get(f"{API}/maps/farms/{field_id}", headers=other),
    ]
    for attempt in attempts:
        assert (await attempt).status_code == 404
    assert (await client.get(f"{API}/fields", headers=other)).json()["total"] == 0
    assert (await client.get(f"{API}/farms", headers=other)).json()["total"] == 0
    assert (await client.get(f"{API}/fields/{field_id}", headers=buyer_auth["headers"])).status_code == 403
    assert (await client.get(f"{API}/fields/{field_id}")).status_code == 401
    spoof = await client.post(
        f"{API}/fields", json={"name": "x", "geometry": square(), "farmer_id": str(uuid.uuid4())}, headers=other
    )
    assert spoof.status_code == 422


@pytest.mark.asyncio
async def test_database_rejects_cross_owner_farm_link(client, farmer_auth, second_farmer_auth, isolated_test_session):
    farm_id = (
        await client.post(f"{API}/farms", json={"name": "Mine"}, headers=farmer_auth["headers"])
    ).json()["id"]
    field_id = (await _create_field(client, second_farmer_auth["headers"]))["id"]
    with pytest.raises(Exception, match="fk_farm_locations_farm_owner"):
        async with isolated_test_session.begin_nested():
            await isolated_test_session.execute(
                text("UPDATE farm_locations SET farm_id = :farm WHERE id = :field"),
                {"farm": farm_id, "field": field_id},
            )


@pytest.mark.asyncio
async def test_legacy_polygon_area_consistent_in_field_map_and_analytics(client, farmer_auth, isolated_test_session):
    headers = farmer_auth["headers"]
    field = await _create_field(client, headers)
    await isolated_test_session.execute(text("UPDATE farm_locations SET area_hectares = 999 WHERE id = :id"), {"id": uuid.UUID(field["id"])})
    await isolated_test_session.commit()
    isolated_test_session.expire_all()
    expected = field["area_sq_m"] / 10_000
    canonical = (await client.get(f"{API}/fields/{field['id']}", headers=headers)).json()
    legacy = (await client.get(f"{API}/maps/farms/{field['id']}", headers=headers)).json()
    analytics = (await client.get(f"{API}/analytics/farmer", headers=headers)).json()
    assert canonical["area_hectares"] == pytest.approx(expected)
    assert legacy["properties"]["area_hectares"] == pytest.approx(expected)
    assert analytics["farm_area_hectares"] == pytest.approx(expected)
