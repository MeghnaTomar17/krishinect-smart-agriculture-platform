"""Admin guard and audit, cited search, and scoped analytics."""

import uuid

import pytest

from app.services.admin_cli import promote
from app.services.knowledge_service import ingest
from tests.helpers import collect_paginated, square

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
async def test_admin_routes_are_guarded_and_audited(client, farmer_auth, buyer_auth, admin_headers, marketplace_category_id):
    farmer, buyer = farmer_auth["headers"], buyer_auth["headers"]
    for headers, expected in ((farmer, 403), (buyer, 403), ({}, 401)):
        for path in ("overview", "users", "listings", "reports", "audit"):
            assert (await client.get(f"{API}/admin/{path}", headers=headers)).status_code == expected
        assert (await client.get(f"{API}/admin/market-data/sync", headers=headers)).status_code == expected
        assert (await client.post(f"{API}/admin/market-data/sync", headers=headers, json={"reason":"Attempt sync"})).status_code == expected
    assert (await client.get(f"{API}/admin/market-data/sync", headers=admin_headers)).status_code == 200

    admin_profile = await client.get(f"{API}/users/me", headers=admin_headers)
    assert admin_profile.status_code == 200
    admin_id = admin_profile.json()["id"]
    public_url = f"{API}/crops/listings"
    payload = {"category_id": marketplace_category_id, "price_per_unit": "10",
               "quantity": "5", "unit": "kg", "status": "active"}

    # Unrelated public listing and open moderation report exist before the target.
    control_response = await client.post(public_url, json=payload | {"title": "Unrelated wheat lot"}, headers=farmer)
    assert control_response.status_code == 201
    control_id = control_response.json()["id"]
    assert (await client.post(f"{API}/reports", json={"listing_id": control_id, "reason": "Unrelated report"}, headers=buyer)).status_code == 204

    created = await client.post(public_url, json=payload | {"title": "Wheat lot"}, headers=farmer)
    assert created.status_code == 201
    listing = created.json()
    report = {"listing_id": listing["id"], "reason": "Looks misleading"}
    assert (await client.post(f"{API}/reports", json=report, headers=buyer)).status_code == 204
    open_reports = await collect_paginated(client, f"{API}/admin/reports", params={"status": "open"}, headers=admin_headers)
    matching = [item for item in open_reports if item["listing_id"] == listing["id"]]
    controls = [item for item in open_reports if item["listing_id"] == control_id]
    assert len(matching) == len(controls) == 1
    assert matching[0]["reason"] == "Looks misleading"
    report_id = matching[0]["id"]
    control_report_id = controls[0]["id"]
    before = {item["id"] for item in await collect_paginated(client, public_url)}
    assert {listing["id"], control_id} <= before

    hide = f"{API}/admin/listings/{listing['id']}/hide"
    assert (await client.post(hide, json={"reason": "Confirmed"}, headers=admin_headers)).status_code == 200
    after = {item["id"] for item in await collect_paginated(client, public_url)}
    assert after == before - {listing["id"]}
    scoped = await client.get(public_url, params={"category_id": marketplace_category_id})
    assert scoped.status_code == 200
    assert scoped.json()["total"] == 1
    assert [item["id"] for item in scoped.json()["items"]] == [control_id]
    assert (await client.get(f"{public_url}/{listing['id']}")).status_code == 404
    assert (await client.get(f"{API}/crops/listings/{listing['id']}", headers=buyer)).status_code == 404
    owner_view = await client.get(f"{API}/crops/listings/{listing['id']}", headers=farmer)
    assert owner_view.status_code == 200
    assert owner_view.json()["hidden_reason"] == "Confirmed"
    assert (await client.get(f"{public_url}/{control_id}", headers=buyer)).status_code == 200

    resolve = f"{API}/admin/reports/{report_id}/resolve"
    body = {"status": "resolved", "note": "Listing hidden"}
    assert (await client.post(resolve, json=body, headers=admin_headers)).status_code == 200
    assert (await client.post(resolve, json=body, headers=admin_headers)).status_code == 409
    remaining_reports = await collect_paginated(client, f"{API}/admin/reports", params={"status": "open"}, headers=admin_headers)
    assert {item["id"] for item in remaining_reports} == {item["id"] for item in open_reports} - {report_id}
    assert control_report_id in {item["id"] for item in remaining_reports}
    audit = await collect_paginated(client, f"{API}/admin/audit", headers=admin_headers)
    events = [item for item in audit if item["actor_id"] == admin_id]
    assert sorted((item["action"], item["target_type"], item["target_id"]) for item in events) == [
        ("listing.hide", "listing", listing["id"]), ("report.resolved", "report", report_id)
    ]


@pytest.mark.asyncio
async def test_suspension_ends_sessions_and_spares_admins(client, farmer_auth, admin_headers):
    users = await collect_paginated(client, f"{API}/admin/users", params={"search": farmer_auth["email"]}, headers=admin_headers)
    matches = [item for item in users if item["email"] == farmer_auth["email"]]
    assert len(matches) == 1 and matches[0]["role"] == "farmer"
    target = matches[0]["id"]
    reason = {"reason": "Policy breach"}
    assert (await client.post(f"{API}/admin/users/{target}/suspend", json=reason, headers=admin_headers)).status_code == 200
    assert (await client.get(f"{API}/fields", headers=farmer_auth["headers"])).status_code == 401
    # Never attempt to suspend a pre-existing administrator selected from a global list.
    admin_profile = await client.get(f"{API}/users/me", headers=admin_headers)
    assert admin_profile.status_code == 200 and admin_profile.json()["role"] == "admin"
    admin_id = admin_profile.json()["id"]
    self_suspend = await client.post(f"{API}/admin/users/{admin_id}/suspend", json=reason, headers=admin_headers)
    assert self_suspend.status_code == 409
    missing = await client.post(f"{API}/admin/users/{uuid.uuid4()}/suspend", json=reason, headers=admin_headers)
    assert missing.status_code == 404


@pytest.mark.asyncio
async def test_knowledge_search_cites_sources_or_reports_no_evidence(client, buyer_auth, isolated_test_session):
    from sqlalchemy import func, select
    from app.models.governance import KnowledgeDocument, KnowledgeChunk

    headers = buyer_auth["headers"]
    # The corpus is intentionally shared, including previously approved owner documents.
    before = await isolated_test_session.scalar(select(func.count(KnowledgeDocument.id)))
    tag = uuid.uuid4().hex
    term = f"krishinectfixture{tag}"
    other_term = f"krishinectmissing{tag}"
    empty = (await client.get(f"{API}/knowledge/search", params={"q": term}, headers=headers)).json()
    assert (empty["corpus_documents"], empty["sufficient_evidence"], empty["passages"]) == (before, False, [])
    text = f"# Test sheet\n\n## Watering\n\n{term} Irrigation timing depends on soil moisture in this test fixture."
    values = dict(source_key=f"fixture-{tag}", title=f"Fixture sheet {tag}", publisher="Test suite", licence="test fixture")
    await ingest(isolated_test_session, f"Unrelated control {other_term}", source_key=f"control-{tag}", title=f"Control {tag}", publisher="Control publisher", licence="test fixture")
    assert await ingest(isolated_test_session, text, **values) == 1
    assert await ingest(isolated_test_session, text, **values) == 1
    assert await isolated_test_session.scalar(select(func.count(KnowledgeChunk.id)).join(KnowledgeDocument).where(KnowledgeDocument.source_key == values["source_key"])) == 1
    found = (await client.get(f"{API}/knowledge/search", params={"q": term}, headers=headers)).json()
    assert found["mode"] == "cited_search"
    assert found["corpus_documents"] == before + 2 and found["sufficient_evidence"] is True
    assert len(found["passages"]) == 1
    assert found["passages"][0]["document_title"] == values["title"]
    assert found["passages"][0]["section"] == "Watering"
    assert found["passages"][0]["publisher"] == "Test suite"
    unrelated = (await client.get(f"{API}/knowledge/search", params={"q": f"krishinectabsent{tag}"}, headers=headers)).json()
    assert unrelated["corpus_documents"] == before + 2 and unrelated["sufficient_evidence"] is False and unrelated["passages"] == []
    assert (await client.get(f"{API}/knowledge/search?q=irrigation")).status_code == 401


@pytest.mark.asyncio
async def test_knowledge_catalogue_admin_publish_browse_detail_filter_and_remove(client, buyer_auth, admin_headers):
    tag = uuid.uuid4().hex
    source_key = f"scheme-fixture-{tag}"
    query = f"krishinectfixture{tag}"
    payload = {
        "source_key": source_key, "title": f"Scheme fixture {tag}", "publisher": "Official fixture source",
        "licence": "Original short summary", "url": "https://example.gov.in/scheme", "region": "Test state",
        "category": "government-scheme", "verified_on": "2026-12-28", "published_on": None,
        "text": f"# Eligibility\n\n{query} Eligibility depends on current state notification.",
        "permissions_confirmed": True, "reason": "Approved test fixture source",
    }
    admin = admin_headers
    user = buyer_auth["headers"]
    assert (await client.get(f"{API}/admin/knowledge", headers=user)).status_code == 403
    assert (await client.post(f"{API}/admin/knowledge", json=payload | {"permissions_confirmed": False}, headers=admin)).status_code == 422
    created = await client.post(f"{API}/admin/knowledge", json=payload, headers=admin)
    assert created.status_code == 200 and created.json()["chunks"] == 1
    repeated = await client.post(f"{API}/admin/knowledge", json=payload, headers=admin)
    assert repeated.status_code == 200 and repeated.json()["chunks"] == 1

    browse = await client.get(f"{API}/knowledge/resources", params={"category": "government-scheme"}, headers=user)
    matches = [item for item in browse.json()["items"] if item["source_key"] == source_key]
    assert len(matches) == 1 and matches[0]["verified_on"] == "2026-12-28"
    detail = await client.get(f"{API}/knowledge/resources/{source_key}", headers=user)
    assert detail.status_code == 200 and query in detail.json()["text"]
    found = await client.get(f"{API}/knowledge/search", params={"q": query, "category": "government-scheme"}, headers=user)
    assert found.status_code == 200 and found.json()["sufficient_evidence"] is True
    assert found.json()["passages"][0]["source_key"] == source_key
    assert found.json()["passages"][0]["verified_on"] == "2026-12-28"

    removed = await client.post(f"{API}/admin/knowledge/{matches[0]['id']}/remove", json={"reason": "Remove test source"}, headers=admin)
    assert removed.status_code == 204
    assert (await client.get(f"{API}/knowledge/resources/{source_key}", headers=user)).status_code == 404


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
