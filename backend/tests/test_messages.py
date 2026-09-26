"""Messaging API tests."""

import pytest

pytestmark = pytest.mark.asyncio


async def test_buyer_messages_farmer_via_listing(client, farmer_auth, buyer_auth):
    listing_response = await client.post(
        "/api/v1/crops/listings",
        headers=farmer_auth["headers"],
        json={
            "category_id": farmer_auth["category_id"],
            "title": "Message Test Wheat",
            "description": "For messaging test",
            "price_per_unit": "2200.00",
            "quantity": "10.00",
            "unit": "quintal",
            "status": "active",
        },
    )
    listing_id = listing_response.json()["id"]

    send_response = await client.post(
        "/api/v1/messages",
        headers=buyer_auth["headers"],
        json={
            "listing_id": listing_id,
            "body": "Hello, is this still available?",
        },
    )
    assert send_response.status_code == 201
    message = send_response.json()
    assert message["body"] == "Hello, is this still available?"
    assert message["listing_id"] == listing_id

    farmer_threads = await client.get("/api/v1/messages/threads", headers=farmer_auth["headers"])
    assert farmer_threads.status_code == 200
    threads = farmer_threads.json()
    assert len(threads) >= 1

    buyer_me = await client.get("/api/v1/users/me", headers=buyer_auth["headers"])
    assert buyer_me.status_code == 200
    buyer_id = buyer_me.json()["id"]

    conversation = await client.get(
        f"/api/v1/messages/with/{buyer_id}",
        headers=farmer_auth["headers"],
    )
    assert conversation.status_code == 200
    messages = conversation.json()
    assert len(messages) >= 1
    assert messages[0]["status"] == "read"

    reply_response = await client.post(
        "/api/v1/messages",
        headers=farmer_auth["headers"],
        json={
            "recipient_id": buyer_id,
            "listing_id": listing_id,
            "body": "Yes, it is available.",
        },
    )
    assert reply_response.status_code == 201


async def test_cannot_message_yourself(client, buyer_auth):
    buyer_me = await client.get("/api/v1/users/me", headers=buyer_auth["headers"])
    buyer_id = buyer_me.json()["id"]

    response = await client.post(
        "/api/v1/messages",
        headers=buyer_auth["headers"],
        json={
            "recipient_id": buyer_id,
            "body": "Talking to myself",
        },
    )
    assert response.status_code == 400


async def test_mark_message_read(client, farmer_auth, buyer_auth):
    listing_response = await client.post(
        "/api/v1/crops/listings",
        headers=farmer_auth["headers"],
        json={
            "category_id": farmer_auth["category_id"],
            "title": "Read Test Crop",
            "description": "For read test",
            "price_per_unit": "1500.00",
            "quantity": "5.00",
            "unit": "quintal",
            "status": "active",
        },
    )
    listing_id = listing_response.json()["id"]

    send_response = await client.post(
        "/api/v1/messages",
        headers=buyer_auth["headers"],
        json={
            "listing_id": listing_id,
            "body": "Please confirm availability.",
        },
    )
    message_id = send_response.json()["id"]

    read_response = await client.patch(
        f"/api/v1/messages/{message_id}/read",
        headers=farmer_auth["headers"],
    )
    assert read_response.status_code == 200
    assert read_response.json()["status"] == "read"

    buyer_read = await client.patch(
        f"/api/v1/messages/{message_id}/read",
        headers=buyer_auth["headers"],
    )
    assert buyer_read.status_code == 403
