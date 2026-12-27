"""Admin guard and audit, cited search, and scoped analytics."""

import uuid

import pytest

from app.services.admin_cli import promote
from app.services.knowledge_service import ingest
from tests.helpers import square

API = "/api/v1"


@pytest.fixture
async def admin_headers(client, second_farmer_auth, isolated_test_session):
    email = second_farmer_auth["email"]
    await promote(isolated_test_session, email)
    stale = await client.get(f"{API}/admin/overview", headers=second_farmer_auth["headers"])
    assert stale.status_code == 401
    login = await client.post(f"{API}/auth/login", json={"email": email, "password": "securepass123"})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.mark.asyncio
async def test_admin_routes_are_guarded_and_audited(client, farmer_auth, buyer_auth, admin_headers):
    farmer, buyer = farmer_auth["headers"], buyer_auth["headers"]
    for headers, expected in ((farmer, 403), (buyer, 403), ({}, 401)):
        for path in ("overview", "users", "listings", "reports", "audit"):
            assert (await client.get(f"{API}/admin/{path}", headers=headers)).status_code == expected

    listing = (
        await client.post(
            f"{API}/crops/listings",
            json={"category_id": farmer_auth["category_id"], "title": "Wheat lot", "price_per_unit": "10",
                  "quantity": "5", "unit": "kg", "status": "active"},
            headers=farmer,
        )
    ).json()
    report = {"listing_id": listing["id"], "reason": "Looks misleading"}
    assert (await client.post(f"{API}/reports", json=report, headers=buyer)).status_code == 204
    open_reports = (await client.get(f"{API}/admin/reports?status=open", headers=admin_headers)).json()
    assert open_reports["total"] == 1

    hide = f"{API}/admin/listings/{listing['id']}/hide"
    assert (await client.post(hide, json={"reason": "Confirmed"}, headers=admin_headers)).status_code == 200
    assert (await client.get(f"{API}/crops/listings")).json()["total"] == 0
    assert (await client.get(f"{API}/crops/listings/{listing['id']}", headers=buyer)).status_code == 404
    owner_view = await client.get(f"{API}/crops/listings/{listing['id']}", headers=farmer)
    assert owner_view.json()["hidden_reason"] == "Confirmed"

    resolve = f"{API}/admin/reports/{open_reports['items'][0]['id']}/resolve"
    body = {"status": "resolved", "note": "Listing hidden"}
    assert (await client.post(resolve, json=body, headers=admin_headers)).status_code == 200
    assert (await client.post(resolve, json=body, headers=admin_headers)).status_code == 409
    actions = [item["action"] for item in (await client.get(f"{API}/admin/audit", headers=admin_headers)).json()["items"]]
    assert sorted(actions) == ["listing.hide", "report.resolved"]


@pytest.mark.asyncio
async def test_suspension_ends_sessions_and_spares_admins(client, farmer_auth, admin_headers):
    users = (await client.get(f"{API}/admin/users?search={farmer_auth['email']}", headers=admin_headers)).json()
    target = users["items"][0]["id"]
    reason = {"reason": "Policy breach"}
    assert (await client.post(f"{API}/admin/users/{target}/suspend", json=reason, headers=admin_headers)).status_code == 200
    assert (await client.get(f"{API}/fields", headers=farmer_auth["headers"])).status_code == 401
    admins = (await client.get(f"{API}/admin/users?page_size=100", headers=admin_headers)).json()["items"]
    admin_id = next(item["id"] for item in admins if item["role"] == "admin")
    self_suspend = await client.post(f"{API}/admin/users/{admin_id}/suspend", json=reason, headers=admin_headers)
    assert self_suspend.status_code == 409
    missing = await client.post(f"{API}/admin/users/{uuid.uuid4()}/suspend", json=reason, headers=admin_headers)
    assert missing.status_code == 404


@pytest.mark.asyncio
async def test_knowledge_search_cites_sources_or_reports_no_evidence(client, buyer_auth, isolated_test_session):
    headers = buyer_auth["headers"]
    empty = (await client.get(f"{API}/knowledge/search?q=irrigation", headers=headers)).json()
    assert (empty["corpus_documents"], empty["sufficient_evidence"], empty["passages"]) == (0, False, [])
    text = "# Test sheet\n\n## Watering\n\nIrrigation timing depends on soil moisture in this test fixture."
    values = dict(source_key="fixture", title="Fixture sheet", publisher="Test suite", licence="test fixture")
    assert await ingest(isolated_test_session, text, **values) == 1
    assert await ingest(isolated_test_session, text, **values) == 1
    found = (await client.get(f"{API}/knowledge/search?q=irrigation", headers=headers)).json()
    assert found["mode"] == "cited_search"
    assert found["passages"][0]["section"] == "Watering"
    assert found["passages"][0]["publisher"] == "Test suite"
    unrelated = (await client.get(f"{API}/knowledge/search?q=spacecraft", headers=headers)).json()
    assert unrelated["sufficient_evidence"] is False
    assert (await client.get(f"{API}/knowledge/search?q=irrigation")).status_code == 401


@pytest.mark.asyncio
async def test_analytics_count_only_the_callers_records(client, farmer_auth, second_farmer_auth, buyer_auth):
    owner, other = farmer_auth["headers"], second_farmer_auth["headers"]
    field = (await client.post(f"{API}/fields", json={"name": "Plot", "geometry": square()}, headers=owner)).json()
    await client.post(f"{API}/fields/{field['id']}/crop-cycles", json={"crop_name": "Rice"}, headers=owner)
    mine = (await client.get(f"{API}/analytics/farmer", headers=owner)).json()
    assert mine["crop_cycles_by_status"] == {"planned": 1}
    theirs = (await client.get(f"{API}/analytics/farmer", headers=other)).json()
    assert theirs["crop_cycles_by_status"] == {} and theirs["farm_count"] == 0
    buyer = (await client.get(f"{API}/analytics/buyer", headers=buyer_auth["headers"])).json()
    assert buyer == {"inquiries_by_status": {}, "favorite_count": 0, "conversation_count": 0}
    assert (await client.get(f"{API}/analytics/buyer", headers=owner)).status_code == 403
