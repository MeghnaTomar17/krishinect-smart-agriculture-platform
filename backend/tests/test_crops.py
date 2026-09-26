"""Marketplace listing tests."""

import io
import uuid

import pytest

pytestmark = pytest.mark.asyncio


def listing_payload(category_id: str, title: str = "Fresh Wheat", status: str = "active"):
    return {
        "category_id": category_id,
        "title": title,
        "description": "High quality produce",
        "price_per_unit": "2200.00",
        "quantity": "50.00",
        "unit": "quintal",
        "status": status,
    }


async def test_create_listing_crud(client, farmer_auth):
    headers = farmer_auth["headers"]
    category_id = farmer_auth["category_id"]

    create_response = await client.post(
        "/api/v1/crops/listings",
        headers=headers,
        json=listing_payload(category_id, "Premium Wheat"),
    )
    assert create_response.status_code == 201
    listing = create_response.json()
    listing_id = listing["id"]
    assert listing["title"] == "Premium Wheat"
    assert listing["status"] == "active"

    get_response = await client.get(f"/api/v1/crops/listings/{listing_id}")
    assert get_response.status_code == 200
    assert get_response.json()["farmer"]["display_name"] == "Test Farmer"

    update_response = await client.put(
        f"/api/v1/crops/listings/{listing_id}",
        headers=headers,
        json={"title": "Updated Wheat", "price_per_unit": "2300.00"},
    )
    assert update_response.status_code == 200
    assert update_response.json()["title"] == "Updated Wheat"

    status_response = await client.patch(
        f"/api/v1/crops/listings/{listing_id}/status",
        headers=headers,
        json={"status": "sold"},
    )
    assert status_response.status_code == 200
    assert status_response.json()["status"] == "sold"

    delete_response = await client.delete(
        f"/api/v1/crops/listings/{listing_id}",
        headers=headers,
    )
    assert delete_response.status_code == 204


async def test_browse_search_filter_pagination(client, farmer_auth):
    headers = farmer_auth["headers"]
    category_id = farmer_auth["category_id"]

    for index, title in enumerate(["Alpha Wheat", "Beta Rice", "Gamma Wheat"]):
        await client.post(
            "/api/v1/crops/listings",
            headers=headers,
            json=listing_payload(category_id, title),
        )

    search_response = await client.get("/api/v1/crops/listings", params={"search": "Wheat"})
    assert search_response.status_code == 200
    search_data = search_response.json()
    assert search_data["total"] >= 2
    assert all("Wheat" in item["title"] for item in search_data["items"])

    page_response = await client.get(
        "/api/v1/crops/listings",
        params={"page": 1, "page_size": 1, "sort_by": "title", "sort_order": "asc"},
    )
    assert page_response.status_code == 200
    page_data = page_response.json()
    assert page_data["page_size"] == 1
    assert page_data["pages"] >= 1

    state_response = await client.get(
        "/api/v1/crops/listings",
        params={"state": "Maharashtra", "min_price": "2000"},
    )
    assert state_response.status_code == 200
    assert state_response.json()["total"] >= 1


async def test_my_listings_and_analytics(client, farmer_auth):
    headers = farmer_auth["headers"]
    category_id = farmer_auth["category_id"]

    await client.post(
        "/api/v1/crops/listings",
        headers=headers,
        json=listing_payload(category_id, "Draft Listing", status="draft"),
    )
    await client.post(
        "/api/v1/crops/listings",
        headers=headers,
        json=listing_payload(category_id, "Active Listing", status="active"),
    )

    mine_response = await client.get("/api/v1/crops/listings/mine", headers=headers)
    assert mine_response.status_code == 200
    assert mine_response.json()["total"] >= 2

    analytics_response = await client.get("/api/v1/crops/listings/analytics", headers=headers)
    assert analytics_response.status_code == 200
    analytics = analytics_response.json()
    assert analytics["total_listings"] >= 2
    assert analytics["active_listings"] >= 1
    assert analytics["draft_listings"] >= 1


async def test_authorization_rules(client, farmer_auth, buyer_auth):
    category_id = farmer_auth["category_id"]
    create_response = await client.post(
        "/api/v1/crops/listings",
        headers=farmer_auth["headers"],
        json=listing_payload(category_id, "Protected Listing"),
    )
    listing_id = create_response.json()["id"]

    buyer_create = await client.post(
        "/api/v1/crops/listings",
        headers=buyer_auth["headers"],
        json=listing_payload(category_id),
    )
    assert buyer_create.status_code == 403

    buyer_update = await client.put(
        f"/api/v1/crops/listings/{listing_id}",
        headers=buyer_auth["headers"],
        json={"title": "Hacked"},
    )
    assert buyer_update.status_code == 403

    farmer_b_update = await client.put(
        f"/api/v1/crops/listings/{listing_id}",
        headers={"Authorization": "Bearer invalid"},
        json={"title": "Hacked"},
    )
    assert farmer_b_update.status_code == 401


async def test_image_upload(client, farmer_auth):
    png_bytes = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
        b"\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc``\x00\x00\x00\x04\x00\x01\xd5\xd9e\xe7\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    files = {"file": ("test.png", io.BytesIO(png_bytes), "image/png")}
    response = await client.post(
        "/api/v1/crops/uploads/image",
        headers=farmer_auth["headers"],
        files=files,
    )
    assert response.status_code == 200
    assert response.json()["image_url"].startswith("/uploads/listings/")

    buyer_upload = await client.post(
        "/api/v1/crops/uploads/image",
        headers={"Authorization": "Bearer invalid"},
        files=files,
    )
    assert buyer_upload.status_code == 401
