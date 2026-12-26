"""Marketplace listing tests."""

import io
import tempfile
import uuid
from pathlib import Path

import pytest
from PIL import Image

from app.core.config import get_settings

pytestmark = pytest.mark.asyncio


@pytest.fixture
def temporary_upload_directory():
    with tempfile.TemporaryDirectory(prefix="krishinect-upload-test-", dir=Path.cwd()) as directory:
        yield Path(directory)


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
    assert delete_response.status_code == 409
    owner_detail = await client.get(f"/api/v1/crops/listings/{listing_id}", headers=headers)
    assert owner_detail.status_code == 200
    assert owner_detail.json()["status"] == "sold"


async def test_listing_state_transitions_are_bounded(client, farmer_auth):
    headers = farmer_auth["headers"]
    response = await client.post(
        "/api/v1/crops/listings",
        headers=headers,
        json=listing_payload(farmer_auth["category_id"], "Lifecycle Wheat", status="draft"),
    )
    listing_id = response.json()["id"]

    publish = await client.patch(
        f"/api/v1/crops/listings/{listing_id}/status", headers=headers, json={"status": "active"}
    )
    assert publish.status_code == 200
    unpublish_by_archiving = await client.patch(
        f"/api/v1/crops/listings/{listing_id}/status", headers=headers, json={"status": "archived"}
    )
    assert unpublish_by_archiving.status_code == 200
    reactivate = await client.patch(
        f"/api/v1/crops/listings/{listing_id}/status", headers=headers, json={"status": "active"}
    )
    assert reactivate.status_code == 200
    mark_sold = await client.patch(
        f"/api/v1/crops/listings/{listing_id}/status", headers=headers, json={"status": "sold"}
    )
    assert mark_sold.status_code == 200

    cannot_reopen = await client.patch(
        f"/api/v1/crops/listings/{listing_id}/status", headers=headers, json={"status": "active"}
    )
    cannot_edit = await client.put(
        f"/api/v1/crops/listings/{listing_id}", headers=headers, json={"title": "Sold edit"}
    )
    assert cannot_reopen.status_code == cannot_edit.status_code == 409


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


async def test_browse_combined_price_quantity_location_and_stable_pagination(client, farmer_auth):
    headers = farmer_auth["headers"]
    category_id = farmer_auth["category_id"]
    for title, price, quantity in (
        ("Filter Alpha", "100.00", "5.00"),
        ("Filter Beta", "200.00", "15.00"),
        ("Filter Gamma", "300.00", "25.00"),
        ("Filter Delta", "200.00", "12.00"),
    ):
        payload = listing_payload(category_id, title)
        payload.update(price_per_unit=price, quantity=quantity)
        created = await client.post("/api/v1/crops/listings", headers=headers, json=payload)
        assert created.status_code == 201

    combined = await client.get(
        "/api/v1/crops/listings",
        params={
            "category_id": category_id,
            "state": "Maharashtra",
            "district": "Pune",
            "min_price": "150",
            "max_price": "250",
            "min_quantity": "10",
            "max_quantity": "20",
            "sort_by": "price_per_unit",
            "sort_order": "asc",
        },
    )
    assert combined.status_code == 200
    assert combined.json()["total"] == 2
    assert {item["title"] for item in combined.json()["items"]} == {"Filter Beta", "Filter Delta"}
    assert all(item["price_per_unit"] == "200.00" for item in combined.json()["items"])
    assert all(item["quantity"] in {"12.00", "15.00"} for item in combined.json()["items"])

    first = await client.get(
        "/api/v1/crops/listings",
        params={"search": "Filter", "page": 1, "page_size": 1, "sort_by": "title", "sort_order": "asc"},
    )
    second = await client.get(
        "/api/v1/crops/listings",
        params={"search": "Filter", "page": 2, "page_size": 1, "sort_by": "title", "sort_order": "asc"},
    )
    assert first.status_code == second.status_code == 200
    assert first.json()["items"][0]["title"] == "Filter Alpha"
    assert second.json()["items"][0]["title"] == "Filter Beta"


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

    public_browse = await client.get("/api/v1/crops/listings", params={"status": "draft"})
    assert public_browse.status_code == 200
    assert all(item["status"] == "active" for item in public_browse.json()["items"])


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


async def test_inactive_listing_detail_is_owner_only(client, farmer_auth, buyer_auth):
    response = await client.post(
        "/api/v1/crops/listings",
        headers=farmer_auth["headers"],
        json=listing_payload(farmer_auth["category_id"], "Private Draft", status="draft"),
    )
    listing_id = response.json()["id"]

    assert (await client.get(f"/api/v1/crops/listings/{listing_id}")).status_code == 404
    assert (
        await client.get(
            f"/api/v1/crops/listings/{listing_id}",
            headers=buyer_auth["headers"],
        )
    ).status_code == 404
    assert (
        await client.get(
            f"/api/v1/crops/listings/{listing_id}",
            headers=farmer_auth["headers"],
        )
    ).status_code == 200

    logout = await client.post("/api/v1/auth/logout-all", headers=farmer_auth["headers"])
    assert logout.status_code == 204
    revoked = await client.get(f"/api/v1/crops/listings/{listing_id}", headers=farmer_auth["headers"])
    assert revoked.status_code == 401


async def test_buyer_cannot_message_non_active_listing(client, farmer_auth, buyer_auth):
    response = await client.post(
        "/api/v1/crops/listings",
        headers=farmer_auth["headers"],
        json=listing_payload(farmer_auth["category_id"], "Private Draft", status="draft"),
    )
    message = await client.post(
        "/api/v1/messages",
        headers=buyer_auth["headers"],
        json={"listing_id": response.json()["id"], "body": "Is this available?"},
    )
    assert message.status_code == 404


async def test_image_upload(client, farmer_auth, monkeypatch, temporary_upload_directory):
    monkeypatch.setattr(get_settings(), "UPLOAD_DIR", str(temporary_upload_directory))
    png_buffer = io.BytesIO()
    Image.new("RGB", (1, 1), color=(30, 120, 40)).save(png_buffer, format="PNG")
    png_bytes = png_buffer.getvalue()
    files = {"file": ("test.png", io.BytesIO(png_bytes), "image/png")}
    response = await client.post(
        "/api/v1/crops/uploads/image",
        headers=farmer_auth["headers"],
        files=files,
    )
    assert response.status_code == 200
    assert response.json()["image_url"].startswith("/uploads/listings/")
    saved_images = list((temporary_upload_directory / "listings").glob("*.png"))
    assert len(saved_images) == 1
    with Image.open(saved_images[0]) as saved_image:
        assert saved_image.format == "PNG"
        saved_image.verify()

    malformed = await client.post(
        "/api/v1/crops/uploads/image",
        headers=farmer_auth["headers"],
        files={"file": ("broken.png", io.BytesIO(b"not a PNG"), "image/png")},
    )
    assert malformed.status_code == 400

    buyer_upload = await client.post(
        "/api/v1/crops/uploads/image",
        headers={"Authorization": "Bearer invalid"},
        files=files,
    )
    assert buyer_upload.status_code == 401


async def test_listing_image_replacement_requires_stored_file_and_preserves_uploads(
    client, farmer_auth, monkeypatch, temporary_upload_directory
):
    monkeypatch.setattr(get_settings(), "UPLOAD_DIR", str(temporary_upload_directory))

    async def upload(color: tuple[int, int, int]) -> str:
        buffer = io.BytesIO()
        Image.new("RGB", (2, 2), color=color).save(buffer, format="PNG")
        response = await client.post(
            "/api/v1/crops/uploads/image",
            headers=farmer_auth["headers"],
            files={"file": ("listing.png", io.BytesIO(buffer.getvalue()), "image/png")},
        )
        assert response.status_code == 200
        return response.json()["image_url"]

    first_image = await upload((30, 120, 40))
    second_image = await upload((120, 30, 40))
    created = await client.post(
        "/api/v1/crops/listings",
        headers=farmer_auth["headers"],
        json={**listing_payload(farmer_auth["category_id"], "Image Replace Wheat"), "image_url": first_image},
    )
    assert created.status_code == 201
    listing_id = created.json()["id"]

    replaced = await client.put(
        f"/api/v1/crops/listings/{listing_id}",
        headers=farmer_auth["headers"],
        json={"image_url": second_image},
    )
    assert replaced.status_code == 200
    assert replaced.json()["image_url"] == second_image
    image_directory = temporary_upload_directory / "listings"
    first_file = image_directory / first_image.rsplit("/", 1)[-1]
    second_file = image_directory / second_image.rsplit("/", 1)[-1]
    assert first_file.is_file() and second_file.is_file()

    invalid_reference = await client.put(
        f"/api/v1/crops/listings/{listing_id}",
        headers=farmer_auth["headers"],
        json={"image_url": "/uploads/listings/missing.png"},
    )
    assert invalid_reference.status_code == 400
    current = await client.get(f"/api/v1/crops/listings/{listing_id}", headers=farmer_auth["headers"])
    assert current.status_code == 200
    assert current.json()["image_url"] == second_image
    assert first_file.is_file() and second_file.is_file()
