"""Messaging API tests."""

import re
import uuid

import pytest
from app.services.email_delivery import _memory_sender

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


async def test_conversation_cursor_is_stable_and_participant_scoped(client, farmer_auth, buyer_auth):
    farmer = await client.get("/api/v1/farmers/profile", headers=farmer_auth["headers"])
    farmer_user_id = farmer.json()["user_id"]
    sent_messages = []
    for body in ("First", "Second", "Third"):
        sent = await client.post(
            "/api/v1/messages",
            headers=buyer_auth["headers"],
            json={"recipient_id": farmer_user_id, "body": body},
        )
        assert sent.status_code == 201
        sent_messages.append(sent.json())
    sent_ids = [
        message["id"]
        for message in sorted(sent_messages, key=lambda item: (item["created_at"], item["id"]))
    ]

    first_page = await client.get(
        f"/api/v1/messages/with/{farmer_user_id}",
        headers=buyer_auth["headers"],
        params={"limit": 2},
    )
    assert first_page.status_code == 200
    assert [message["id"] for message in first_page.json()] == sent_ids[:2]
    assert first_page.headers["x-has-more"] == "true"

    next_page = await client.get(
        f"/api/v1/messages/with/{farmer_user_id}",
        headers=buyer_auth["headers"],
        params={
            "limit": 2,
            "before_created_at": first_page.headers["x-next-before-created-at"],
            "before_id": first_page.headers["x-next-before-id"],
        },
    )
    assert next_page.status_code == 200
    assert [message["id"] for message in next_page.json()] == sent_ids[2:]
    assert next_page.headers["x-has-more"] == "false"

    unrelated_email = f"unrelated-{uuid.uuid4().hex[:8]}@example.com"
    _memory_sender.messages.clear()
    registration = await client.post(
        "/api/v1/auth/register/buyer",
        json={"email": unrelated_email, "password": "SecurePass123!", "display_name": "Other Buyer"},
    )
    assert registration.status_code == 202
    verification_token = re.search(r"[#?&]token=([A-Za-z0-9_-]+)", _memory_sender.messages[0].text)
    assert verification_token is not None
    assert (await client.post(
        "/api/v1/auth/email/verification/confirm", json={"token": verification_token.group(1)}
    )).status_code == 204
    login = await client.post(
        "/api/v1/auth/login", json={"email": unrelated_email, "password": "SecurePass123!"}
    )
    unrelated_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    unrelated = await client.get(f"/api/v1/messages/with/{farmer_user_id}", headers=unrelated_headers)
    assert unrelated.status_code == 200
    assert unrelated.json() == []


async def test_blank_message_body_is_rejected(client, buyer_auth):
    response = await client.post(
        "/api/v1/messages",
        headers=buyer_auth["headers"],
        json={"recipient_id": "00000000-0000-0000-0000-000000000001", "body": "   "},
    )
    assert response.status_code == 422
