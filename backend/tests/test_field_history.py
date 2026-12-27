"""Crop cycle, soil, activity and timeline behaviour on PostGIS."""

import pytest
from sqlalchemy import text

from tests.helpers import square

API = "/api/v1"


async def _field(client, headers, name="Plot"):
    response = await client.post(f"{API}/fields", json={"name": name, "geometry": square()}, headers=headers)
    assert response.status_code == 201, response.text
    return f"{API}/fields/{response.json()['id']}", response.json()["id"]


async def _post(client, url, headers, body, expected=201):
    response = await client.post(url, json=body, headers=headers)
    assert response.status_code == expected, response.text
    return response.json()


@pytest.mark.asyncio
async def test_crop_cycle_lifecycle(client, farmer_auth):
    headers = farmer_auth["headers"]
    base, _ = await _field(client, headers)
    cycle = await _post(client, f"{base}/crop-cycles", headers, {"crop_name": "Soybean"})
    url = f"{base}/crop-cycles/{cycle['id']}"
    assert cycle["status"] == "planned"

    skip = await client.patch(url, json={"status": "harvested", "actual_harvest_date": "2026-10-01"}, headers=headers)
    assert skip.status_code == 409
    active = await client.patch(url, json={"status": "active", "sowing_date": "2026-06-20"}, headers=headers)
    assert active.status_code == 200
    undated = await client.patch(url, json={"status": "harvested"}, headers=headers)
    assert undated.json()["detail"] == "Harvest date is required"
    early = await client.patch(url, json={"status": "harvested", "actual_harvest_date": "2026-01-01"}, headers=headers)
    assert early.status_code == 422
    assert (await client.get(url, headers=headers)).json()["status"] == "active"

    harvested = await client.patch(
        url,
        json={"status": "harvested", "actual_harvest_date": "2026-10-05", "harvest_quantity": 12, "harvest_unit": "quintal"},
        headers=headers,
    )
    assert harvested.status_code == 200
    assert (await client.patch(url, json={"status": "closed"}, headers=headers)).status_code == 200
    final = await client.patch(url, json={"notes": "late edit"}, headers=headers)
    assert final.json()["detail"] == "Crop cycle is closed"


@pytest.mark.asyncio
async def test_soil_and_activity_are_voided_not_edited(client, farmer_auth):
    headers = farmer_auth["headers"]
    base, _ = await _field(client, headers)
    soil = await _post(
        client,
        f"{base}/soil-observations",
        headers,
        {
            "observed_on": "2026-05-01",
            "source": "lab_report",
            "ph": 6.8,
            "measurements": [{"parameter_code": "N", "value": 240, "unit_code": "kg_per_ha"}],
        },
    )
    assert soil["measurements"][0]["value"] == 240
    empty = {"observed_on": "2026-05-01", "source": "lab_report"}
    await _post(client, f"{base}/soil-observations", headers, empty, expected=422)

    voided = await _post(client, f"{base}/soil-observations/{soil['id']}/void", headers, {"reason": "Wrong field"}, 200)
    assert voided["void_reason"] == "Wrong field"
    assert voided["measurements"]
    await _post(client, f"{base}/soil-observations/{soil['id']}/void", headers, {"reason": "again"}, 409)

    activity = await _post(
        client, f"{base}/activities", headers, {"activity_type": "irrigation", "occurred_at": "2026-07-01T06:00:00+05:30"}
    )
    naive = {"activity_type": "irrigation", "occurred_at": "2026-07-01T06:00:00"}
    await _post(client, f"{base}/activities", headers, naive, expected=422)
    await _post(client, f"{base}/activities/{activity['id']}/void", headers, {"reason": "Duplicate"}, 200)


@pytest.mark.asyncio
async def test_cycle_from_another_field_is_rejected(client, farmer_auth, isolated_test_session):
    headers = farmer_auth["headers"]
    first, _ = await _field(client, headers, "First")
    second, second_id = await _field(client, headers, "Second")
    cycle = await _post(client, f"{first}/crop-cycles", headers, {"crop_name": "Wheat"})
    body = {"activity_type": "weeding", "occurred_at": "2026-07-01T06:00:00Z", "crop_cycle_id": cycle["id"]}
    response = await client.post(f"{second}/activities", json=body, headers=headers)
    assert response.status_code == 404
    assert response.json()["detail"] == "Crop cycle not found"
    with pytest.raises(Exception, match="fk_field_activities_cycle"):
        async with isolated_test_session.begin_nested():
            await isolated_test_session.execute(
                text(
                    "INSERT INTO field_activities (id, field_id, crop_cycle_id, activity_type, occurred_at) "
                    "VALUES (gen_random_uuid(), :field, :cycle, 'other', now())"
                ),
                {"field": second_id, "cycle": cycle["id"]},
            )


@pytest.mark.asyncio
async def test_timeline_pages_tied_events_without_gaps(client, farmer_auth):
    headers = farmer_auth["headers"]
    base, _ = await _field(client, headers)
    for _ in range(5):
        await _post(
            client, f"{base}/activities", headers, {"activity_type": "irrigation", "occurred_at": "2026-07-01T06:00:00Z"}
        )
    await _post(client, f"{base}/crop-cycles", headers, {"crop_name": "Rice", "status": "active", "sowing_date": "2026-06-01"})

    seen, cursor = [], None
    while True:
        params = {"limit": 2} | ({"cursor": cursor} if cursor else {})
        page = (await client.get(f"{base}/timeline", params=params, headers=headers)).json()
        seen += [(item["kind"], item["id"]) for item in page["items"]]
        cursor = page["next_cursor"]
        if not cursor:
            break
    whole = (await client.get(f"{base}/timeline", params={"limit": 100}, headers=headers)).json()
    assert seen == [(item["kind"], item["id"]) for item in whole["items"]]
    assert len(seen) == len(set(seen)) == 7
    assert whole["items"][-1]["kind"] == "sowing"
    bad = await client.get(f"{base}/timeline", params={"cursor": "nonsense"}, headers=headers)
    assert bad.status_code == 422


@pytest.mark.asyncio
async def test_history_is_private_and_read_only_when_archived(client, farmer_auth, second_farmer_auth, buyer_auth):
    owner, other = farmer_auth["headers"], second_farmer_auth["headers"]
    base, _ = await _field(client, owner)
    cycle = await _post(client, f"{base}/crop-cycles", owner, {"crop_name": "Onion"})
    paths = ["crop-cycles", f"crop-cycles/{cycle['id']}", "soil-observations", "activities", "timeline"]
    for path in paths:
        assert (await client.get(f"{base}/{path}", headers=other)).status_code == 404
        assert (await client.get(f"{base}/{path}", headers=buyer_auth["headers"])).status_code == 403
        assert (await client.get(f"{base}/{path}")).status_code == 401
    body = {"activity_type": "other", "occurred_at": "2026-07-01T06:00:00Z"}
    await _post(client, f"{base}/activities", other, body, expected=404)

    await _post(client, f"{base}/archive", owner, {}, expected=200)
    await _post(client, f"{base}/activities", owner, body, expected=409)
    assert (await client.get(f"{base}/crop-cycles", headers=owner)).json()["total"] == 1
