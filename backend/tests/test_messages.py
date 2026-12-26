"""Messaging API tests."""

import re
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from app.core.constants import MessageStatus
from app.models.message import Message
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
        for message in sorted(
            sent_messages,
            key=lambda item: (datetime.fromisoformat(item["created_at"]), uuid.UUID(item["id"])),
        )
    ]

    first_page = await client.get(
        f"/api/v1/messages/with/{farmer_user_id}",
        headers=buyer_auth["headers"],
        params={"limit": 2},
    )
    assert first_page.status_code == 200
    # The initial page contains the newest messages, returned in chronological
    # order within the page. The cursor points to its oldest returned message.
    assert [message["id"] for message in first_page.json()] == sent_ids[-2:]
    assert first_page.headers["x-has-more"] == "true"
    assert first_page.headers["x-next-before-id"] == sent_ids[-2]
    assert datetime.fromisoformat(first_page.headers["x-next-before-created-at"]) == datetime.fromisoformat(
        first_page.json()[0]["created_at"]
    )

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
    assert [message["id"] for message in next_page.json()] == sent_ids[:-2]
    assert next_page.headers["x-has-more"] == "false"
    assert "x-next-before-id" not in next_page.headers
    assert "x-next-before-created-at" not in next_page.headers
    assert [message["id"] for message in next_page.json() + first_page.json()] == sent_ids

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
    unrelated_with_cursor = await client.get(
        f"/api/v1/messages/with/{farmer_user_id}",
        headers=unrelated_headers,
        params={
            "before_created_at": first_page.headers["x-next-before-created-at"],
            "before_id": first_page.headers["x-next-before-id"],
        },
    )
    assert unrelated_with_cursor.status_code == 200
    assert unrelated_with_cursor.json() == []
    assert unrelated_with_cursor.headers["x-has-more"] == "false"
    assert "x-next-before-id" not in unrelated_with_cursor.headers
    assert "x-next-before-created-at" not in unrelated_with_cursor.headers


async def test_conversation_cursor_tied_timestamps_three_pages(client, farmer_auth, buyer_auth, isolated_test_session):
    farmer = await client.get("/api/v1/users/me", headers=farmer_auth["headers"])
    buyer = await client.get("/api/v1/users/me", headers=buyer_auth["headers"])
    assert farmer.status_code == buyer.status_code == 200
    farmer_id = uuid.UUID(farmer.json()["id"])
    buyer_id = uuid.UUID(buyer.json()["id"])

    # Explicit microsecond timestamps, intentionally shuffled insert order, and
    # UUID order opposite to time for the boundary messages. Four equal-time
    # rows straddle two page boundaries, in both participant directions.
    tied = datetime(2025, 1, 1, 12, 0, 0, 123456, tzinfo=timezone.utc)
    prefix = uuid.uuid4().int & ~0xFF
    offsets = (99, 2, 3, 4, 5, 1)
    ids = [uuid.UUID(int=prefix | offset) for offset in offsets]
    times = [tied - timedelta(microseconds=1), tied, tied, tied, tied, tied + timedelta(microseconds=1)]
    for index in (4, 0, 3, 5, 1, 2):
        sender, recipient = (buyer_id, farmer_id) if index % 2 == 0 else (farmer_id, buyer_id)
        isolated_test_session.add(Message(
            id=ids[index], sender_id=sender, recipient_id=recipient,
            body=f"Deterministic message {index}", status=MessageStatus.SENT, created_at=times[index],
        ))
    await isolated_test_session.flush()

    expected = [str(message_id) for message_id in ids]
    endpoint = f"/api/v1/messages/with/{farmer_id}"
    first = await client.get(endpoint, headers=buyer_auth["headers"], params={"limit": 2})
    assert first.status_code == 200
    assert [item["id"] for item in first.json()] == expected[4:]
    assert first.headers["x-has-more"] == "true"
    assert first.headers["x-next-before-id"] == expected[4]
    assert datetime.fromisoformat(first.headers["x-next-before-created-at"]) == tied
    repeated = await client.get(endpoint, headers=buyer_auth["headers"], params={"limit": 2})
    assert repeated.status_code == 200
    assert [item["id"] for item in repeated.json()] == expected[4:]
    assert repeated.headers["x-next-before-id"] == first.headers["x-next-before-id"]
    assert repeated.headers["x-next-before-created-at"] == first.headers["x-next-before-created-at"]

    # Equivalent offset must compare as the same instant; the UUID still
    # determines which equal-time rows precede the cursor.
    offset_cursor = tied.astimezone(timezone(timedelta(hours=5, minutes=30))).isoformat()
    middle = await client.get(endpoint, headers=buyer_auth["headers"], params={
        "limit": 2, "before_created_at": offset_cursor, "before_id": first.headers["x-next-before-id"],
    })
    assert middle.status_code == 200
    assert [item["id"] for item in middle.json()] == expected[2:4]
    assert middle.headers["x-has-more"] == "true"
    assert middle.headers["x-next-before-id"] == expected[2]
    assert datetime.fromisoformat(middle.headers["x-next-before-created-at"]) == tied

    oldest = await client.get(endpoint, headers=buyer_auth["headers"], params={
        "limit": 2, "before_created_at": middle.headers["x-next-before-created-at"],
        "before_id": middle.headers["x-next-before-id"],
    })
    assert oldest.status_code == 200
    assert [item["id"] for item in oldest.json()] == expected[:2]
    assert oldest.headers["x-has-more"] == "false"
    assert "x-next-before-id" not in oldest.headers
    assert "x-next-before-created-at" not in oldest.headers
    combined = [item["id"] for item in oldest.json() + middle.json() + first.json()]
    assert combined == expected
    assert len(set(combined)) == len(expected)
    assert [datetime.fromisoformat(item["created_at"]) for item in oldest.json() + middle.json() + first.json()] == times

    # The other authorized participant has the same chronological history.
    reverse = await client.get(
        f"/api/v1/messages/with/{buyer_id}", headers=farmer_auth["headers"], params={"limit": 6},
    )
    assert reverse.status_code == 200
    assert [item["id"] for item in reverse.json()] == expected
    assert reverse.headers["x-has-more"] == "false"


async def test_blank_message_body_is_rejected(client, buyer_auth):
    response = await client.post(
        "/api/v1/messages",
        headers=buyer_auth["headers"],
        json={"recipient_id": "00000000-0000-0000-0000-000000000001", "body": "   "},
    )
    assert response.status_code == 422
