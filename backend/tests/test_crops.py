"""Marketplace listing tests."""

import io
import tempfile
import uuid
from decimal import Decimal
from pathlib import Path

import pytest
from PIL import Image

from app.core.config import get_settings
from app.models.crop_category import CropCategory
from tests.helpers import collect_paginated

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


async def test_create_listing_crud(client, farmer_auth, isolated_test_session):
    headers = farmer_auth["headers"]
    category_id = farmer_auth["category_id"]
    wheat = next(category for category in farmer_auth["categories"] if category.slug == "wheat")
    assert category_id == str(wheat.id) and not wheat.mandi_only

    # A market-only commodity may coexist with legitimate marketplace crops.
    # Keep it inside the rollback fixture and test the actual API restriction.
    marker = uuid.uuid4().hex
    market_only = CropCategory(name=f"000 Market-only {marker}", slug=f"test-mandi-only-{marker}", mandi_only=True)
    isolated_test_session.add(market_only)
    await isolated_test_session.commit()
    categories = await client.get("/api/v1/crops/categories")
    assert categories.status_code == 200
    available = {item["id"] for item in categories.json()}
    assert category_id in available and str(market_only.id) not in available
    rejected = await client.post(
        "/api/v1/crops/listings", headers=headers, json=listing_payload(str(market_only.id))
    )
    assert rejected.status_code == 400 and rejected.json()["detail"] == "Invalid category"

    create_response = await client.post(
        "/api/v1/crops/listings",
        headers=headers,
        json=listing_payload(category_id, "Premium Wheat"),
    )
    assert create_response.status_code == 201, create_response.text
    listing = create_response.json()
    listing_id = listing["id"]
    assert listing["title"] == "Premium Wheat"
    assert listing["status"] == "active"
    assert listing["category_id"] == category_id

    invalid_update = await client.put(
        f"/api/v1/crops/listings/{listing_id}", headers=headers, json={"category_id": str(market_only.id)}
    )
    assert invalid_update.status_code == 400 and invalid_update.json()["detail"] == "Invalid category"

    get_response = await client.get(f"/api/v1/crops/listings/{listing_id}")
    assert get_response.status_code == 200
    assert get_response.json()["farmer"]["display_name"] == "Test Farmer"
    assert get_response.json()["category_id"] == category_id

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


async def test_browse_search_filter_pagination(client, farmer_auth, marketplace_category_id):
    headers = farmer_auth["headers"]
    category_id = marketplace_category_id

    for title in ["Alpha Wheat", "Beta Rice", "Gamma Wheat"]:
        created = await client.post(
            "/api/v1/crops/listings",
            headers=headers,
            json=listing_payload(category_id, title),
        )
        assert created.status_code == 201

    search_response = await client.get("/api/v1/crops/listings", params={"category_id": category_id, "search": "Wheat"})
    assert search_response.status_code == 200
    search_data = search_response.json()
    assert search_data["total"] == 2
    assert all("Wheat" in item["title"] for item in search_data["items"])

    page_response = await client.get(
        "/api/v1/crops/listings",
        params={"category_id": category_id, "page": 1, "page_size": 1, "sort_by": "title", "sort_order": "asc"},
    )
    assert page_response.status_code == 200
    page_data = page_response.json()
    assert page_data["page_size"] == 1
    assert page_data["pages"] == 3
    assert page_data["items"][0]["title"] == "Alpha Wheat"

    state_response = await client.get(
        "/api/v1/crops/listings",
        params={"category_id": category_id, "state": "Maharashtra", "min_price": "2000", "unit": "quintal"},
    )
    assert state_response.status_code == 200
    assert state_response.json()["total"] == 3


async def test_browse_combined_price_quantity_location_and_stable_pagination(client, farmer_auth, marketplace_category_id):
    headers = farmer_auth["headers"]
    category_id = marketplace_category_id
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
            "unit": "quintal",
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
        params={"category_id": category_id, "search": "Filter", "page": 1, "page_size": 1, "sort_by": "title", "sort_order": "asc"},
    )
    second = await client.get(
        "/api/v1/crops/listings",
        params={"category_id": category_id, "search": "Filter", "page": 2, "page_size": 1, "sort_by": "title", "sort_order": "asc"},
    )
    assert first.status_code == second.status_code == 200
    assert first.json()["items"][0]["title"] == "Filter Alpha"
    assert second.json()["items"][0]["title"] == "Filter Beta"


async def test_my_listings_and_analytics(client, farmer_auth, marketplace_category_id):
    headers = farmer_auth["headers"]
    category_id = marketplace_category_id

    draft = await client.post(
        "/api/v1/crops/listings",
        headers=headers,
        json=listing_payload(category_id, "Draft Listing", status="draft"),
    )
    active = await client.post(
        "/api/v1/crops/listings",
        headers=headers,
        json=listing_payload(category_id, "Active Listing", status="active"),
    )
    assert draft.status_code == active.status_code == 201

    mine_response = await client.get("/api/v1/crops/listings/mine", headers=headers)
    assert mine_response.status_code == 200
    assert mine_response.json()["total"] >= 2

    analytics_response = await client.get("/api/v1/crops/listings/analytics", headers=headers)
    assert analytics_response.status_code == 200
    analytics = analytics_response.json()
    assert analytics["total_listings"] >= 2
    assert analytics["active_listings"] >= 1
    assert analytics["draft_listings"] >= 1

    public_browse = await client.get("/api/v1/crops/listings", params={"category_id": category_id, "status": "draft"})
    assert public_browse.status_code == 200
    assert all(item["status"] == "active" for item in public_browse.json()["items"])
    assert public_browse.json()["total"] == 1
    assert [item["id"] for item in public_browse.json()["items"]] == [active.json()["id"]]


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


async def test_unit_comparisons_and_archival_preserve_owner_history(
    client, farmer_auth, buyer_auth, second_farmer_auth, marketplace_category_id
):
    headers = farmer_auth["headers"]
    url = "/api/v1/crops/listings"
    scope = {"category_id": marketplace_category_id}

    # A different seller already has an active kg listing in the same category.
    # Archiving our listing must not make the unrelated seller's listing disappear.
    control_payload = listing_payload(marketplace_category_id, "Unrelated kg lot")
    control_payload.update(unit="kg", quantity="20", price_per_unit="250")
    control = await client.post(url, headers=second_farmer_auth["headers"], json=control_payload)
    assert control.status_code == 201
    control_id = control.json()["id"]

    ids = {}
    for unit in ("kg", "quintal"):
        payload = listing_payload(marketplace_category_id, f"Unit {unit}")
        payload.update(unit=unit, quantity="15", price_per_unit="200")
        response = await client.post("/api/v1/crops/listings", headers=headers, json=payload)
        assert response.status_code == 201
        ids[unit] = response.json()["id"]
    assert (await client.get(url, params={"min_price": 100})).status_code == 422
    assert (await client.get(url, params={"sort_by": "price_per_unit"})).status_code == 422
    matched = await client.get(url, params=scope | {"min_price": 100, "unit": "KG", "sort_by": "price_per_unit", "sort_order": "asc"})
    assert matched.status_code == 200
    assert matched.json()["total"] == 2
    assert [row["id"] for row in matched.json()["items"]] == [ids["kg"], control_id]
    quintal = await client.get(url, params=scope | {"unit": "quintal"})
    assert quintal.status_code == 200
    assert quintal.json()["total"] == 1
    assert [row["id"] for row in quintal.json()["items"]] == [ids["quintal"]]
    analytics_response = await client.get(url + "/analytics", headers=headers)
    assert analytics_response.status_code == 200
    analytics = analytics_response.json()
    assert analytics["total_quantity_listed"] is None and analytics["average_price"] is None
    by_unit = {row["unit"]: (Decimal(row["total_quantity"]), Decimal(row["average_price"])) for row in analytics["by_unit"]}
    assert by_unit == {"kg": (Decimal("15"), Decimal("200")), "quintal": (Decimal("15"), Decimal("200"))}
    assert analytics["total_listings"] == 2  # the unrelated seller is not included
    global_kg_before = {row["id"] for row in await collect_paginated(client, url, params={"unit": "kg"})}
    assert {ids["kg"], control_id} <= global_kg_before
    assert ids["quintal"] not in global_kg_before
    detail = url + "/" + ids["kg"]
    assert (await client.get(detail)).status_code == 200
    assert (await client.delete(detail, headers=buyer_auth["headers"])).status_code == 403
    assert (await client.delete(detail, headers=second_farmer_auth["headers"])).status_code == 404
    assert (await client.delete(detail, headers=headers)).status_code == 204
    assert (await client.delete(detail, headers=headers)).status_code == 204
    assert (await client.get(detail)).status_code == 404
    assert (await client.get(detail, headers=headers)).json()["status"] == "archived"
    assert (await client.get(detail, headers=buyer_auth["headers"])).status_code == 404
    remaining = await client.get(url, params=scope | {"unit": "kg"})
    assert remaining.status_code == 200
    assert remaining.json()["total"] == 1
    assert [row["id"] for row in remaining.json()["items"]] == [control_id]
    removed = await client.get(url, params=scope | {"unit": "kg", "search": "Unit kg"})
    assert removed.status_code == 200
    assert removed.json()["total"] == 0 and removed.json()["items"] == []
    assert (await client.get(url + "/" + control_id)).status_code == 200
    assert (await client.get(url + "/" + ids["quintal"])).status_code == 200
    global_kg_after = {row["id"] for row in await collect_paginated(client, url, params={"unit": "kg"})}
    assert global_kg_after == global_kg_before - {ids["kg"]}
    assert (await client.post("/api/v1/messages", headers=buyer_auth["headers"], json={"listing_id": ids["kg"], "body": "Available?"})).status_code == 404
