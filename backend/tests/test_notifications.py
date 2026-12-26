"""PostgreSQL/PostGIS integration coverage for messaging notifications."""

import uuid

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_message_creates_only_recipient_notification_and_mark_read_is_idempotent(
    client: AsyncClient, farmer_auth: dict, buyer_auth: dict
) -> None:
    farmer_profile = await client.get("/api/v1/farmers/profile", headers=farmer_auth["headers"])
    assert farmer_profile.status_code == 200
    farmer_user_id = farmer_profile.json()["user_id"]
    buyer_user = await client.get("/api/v1/users/me", headers=buyer_auth["headers"])
    assert buyer_user.status_code == 200
    buyer_user_id = buyer_user.json()["id"]

    sent = await client.post(
        "/api/v1/messages",
        headers=buyer_auth["headers"],
        json={"recipient_id": farmer_user_id, "body": "Interested in your harvest"},
    )
    assert sent.status_code == 201
    message_id = sent.json()["id"]

    farmer_notifications = await client.get("/api/v1/notifications", headers=farmer_auth["headers"])
    assert farmer_notifications.status_code == 200
    assert len(farmer_notifications.json()) == 1
    notification = farmer_notifications.json()[0]
    assert notification["type"] == "message.received"
    assert notification["payload"]["message_id"] == message_id
    assert notification["payload"]["sender_id"] == buyer_user_id
    assert notification["payload"]["message_available"] is True
    authorized_conversation = await client.get(
        f"/api/v1/messages/with/{buyer_user_id}", headers=farmer_auth["headers"]
    )
    assert authorized_conversation.status_code == 200
    assert [message["id"] for message in authorized_conversation.json()] == [message_id]

    sender_notifications = await client.get("/api/v1/notifications", headers=buyer_auth["headers"])
    assert sender_notifications.status_code == 200
    assert sender_notifications.json() == []

    path = f"/api/v1/notifications/{notification['id']}/read"
    first = await client.patch(path, headers=farmer_auth["headers"])
    second = await client.patch(path, headers=farmer_auth["headers"])
    assert first.status_code == second.status_code == 200
    assert first.json()["is_read"] is second.json()["is_read"] is True

    cross_owner = await client.patch(path, headers=buyer_auth["headers"])
    assert cross_owner.status_code == 404
    assert cross_owner.json() == {"detail": "Notification not found", "code": "HTTP_404"}


@pytest.mark.asyncio
async def test_failed_message_creation_does_not_create_a_notification(
    client: AsyncClient, farmer_auth: dict, buyer_auth: dict
) -> None:
    missing_user_id = str(uuid.uuid4())
    failed = await client.post(
        "/api/v1/messages",
        headers=buyer_auth["headers"],
        json={"recipient_id": missing_user_id, "body": "This should not persist"},
    )
    assert failed.status_code == 404
    assert failed.json() == {"detail": "Recipient not found", "code": "HTTP_404"}
    notifications = await client.get("/api/v1/notifications", headers=farmer_auth["headers"])
    assert notifications.status_code == 200
    assert notifications.json() == []


@pytest.mark.asyncio
async def test_notification_pagination_count_mark_all_and_message_read_sync(
    client: AsyncClient, farmer_auth: dict, buyer_auth: dict
) -> None:
    farmer_profile = await client.get("/api/v1/farmers/profile", headers=farmer_auth["headers"])
    farmer_user_id = farmer_profile.json()["user_id"]
    buyer_profile = await client.get("/api/v1/users/me", headers=buyer_auth["headers"])
    buyer_user_id = buyer_profile.json()["id"]

    for body in ("One", "Two", "Three"):
        response = await client.post(
            "/api/v1/messages",
            headers=buyer_auth["headers"],
            json={"recipient_id": farmer_user_id, "body": body},
        )
        assert response.status_code == 201

    page = await client.get(
        "/api/v1/notifications", headers=farmer_auth["headers"], params={"limit": 2, "offset": 0}
    )
    assert page.status_code == 200
    assert len(page.json()) == 2
    assert page.headers["x-has-more"] == "true"
    next_page = await client.get(
        "/api/v1/notifications", headers=farmer_auth["headers"], params={"limit": 2, "offset": 2}
    )
    assert next_page.status_code == 200
    assert len(next_page.json()) == 1
    assert next_page.headers["x-has-more"] == "false"
    unread = await client.get("/api/v1/notifications/unread-count", headers=farmer_auth["headers"])
    assert unread.json() == {"unread_count": 3}

    conversation = await client.get(
        f"/api/v1/messages/with/{buyer_user_id}", headers=farmer_auth["headers"]
    )
    assert conversation.status_code == 200
    assert all(message["status"] == "read" for message in conversation.json())
    after_open = await client.get("/api/v1/notifications/unread-count", headers=farmer_auth["headers"])
    assert after_open.json() == {"unread_count": 0}

    await client.post(
        "/api/v1/messages",
        headers=buyer_auth["headers"],
        json={"recipient_id": farmer_user_id, "body": "Follow up"},
    )
    mark_all = await client.patch("/api/v1/notifications/read-all", headers=farmer_auth["headers"])
    assert mark_all.status_code == 200
    assert mark_all.json() == {"updated_count": 1}
    after_mark_all = await client.get("/api/v1/notifications/unread-count", headers=farmer_auth["headers"])
    assert after_mark_all.json() == {"unread_count": 0}
    sender_count = await client.get("/api/v1/notifications/unread-count", headers=buyer_auth["headers"])
    assert sender_count.json() == {"unread_count": 0}
