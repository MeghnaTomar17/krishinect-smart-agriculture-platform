"""Database-independent notification ownership and event persistence checks."""

import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from app.services.notification_service import NotificationService
from security_tests.async_helpers import run_immediate


def test_message_event_is_staged_without_committing() -> None:
    sender_id, recipient_id, message_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    db = MagicMock()
    NotificationService().create_message_received(
        db,
        SimpleNamespace(id=message_id, sender_id=sender_id, recipient_id=recipient_id, listing_id=None),
        SimpleNamespace(id=sender_id),
    )
    event = db.add.call_args.args[0]
    assert event.user_id == recipient_id
    assert event.type == "message.received"
    assert event.payload["message_id"] == str(message_id)
    db.commit.assert_not_called()


def test_listing_filters_by_owner_and_read_state() -> None:
    owner = SimpleNamespace(id=uuid.uuid4())
    row = SimpleNamespace(
        id=uuid.uuid4(), type="message.received",
        payload={"message_id": str(uuid.uuid4()), "sender_id": str(uuid.uuid4())},
        is_read=False, created_at=datetime.now(timezone.utc),
    )
    result = MagicMock()
    result.scalars.return_value.all.return_value = [row]
    referenced_message_result = MagicMock()
    referenced_message_result.all.return_value = []
    db = MagicMock()
    db.execute = AsyncMock(side_effect=[result, referenced_message_result])
    notifications = run_immediate(NotificationService().list_for_user(db, owner, unread_only=True))
    assert notifications.has_more is False
    notifications = notifications.items
    assert len(notifications) == 1 and notifications[0].id == row.id
    assert notifications[0].payload["sender_id"] is None
    assert notifications[0].payload["message_available"] is False
    assert db.execute.await_count == 2
    query = str(db.execute.await_args_list[0].args[0])
    assert "notifications.user_id" in query
    assert "notifications.is_read IS false" in query


def test_notification_reference_is_validated_in_one_batch_and_sender_is_authoritative() -> None:
    owner_id, sender_id, message_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    row = SimpleNamespace(
        id=uuid.uuid4(), type="message.received",
        payload={"message_id": str(message_id), "sender_id": str(uuid.uuid4())},
        is_read=False, created_at=datetime.now(timezone.utc),
    )
    notification_result = MagicMock()
    notification_result.scalars.return_value.all.return_value = [row]
    message_result = MagicMock()
    message_result.all.return_value = [(message_id, sender_id)]
    db = MagicMock()
    db.execute = AsyncMock(side_effect=[notification_result, message_result])

    page = run_immediate(
        NotificationService().list_for_user(db, SimpleNamespace(id=owner_id))
    )
    assert page.has_more is False
    notifications = page.items

    assert len(notifications) == 1
    assert notifications[0].payload["sender_id"] == str(sender_id)
    assert notifications[0].payload["message_available"] is True
    assert db.execute.await_count == 2
    reference_query = str(db.execute.await_args_list[1].args[0])
    assert "messages.recipient_id" in reference_query
    assert "messages.id IN" in reference_query


def test_malformed_notification_payload_is_returned_without_a_broken_link() -> None:
    row = SimpleNamespace(
        id=uuid.uuid4(), type="message.received", payload=["invalid-json-shape"],
        is_read=False, created_at=datetime.now(timezone.utc),
    )
    result = MagicMock()
    result.scalars.return_value.all.return_value = [row]
    db = MagicMock()
    db.execute = AsyncMock(return_value=result)

    page = run_immediate(
        NotificationService().list_for_user(db, SimpleNamespace(id=uuid.uuid4()))
    )
    notifications = page.items

    assert len(notifications) == 1
    assert notifications[0].payload == {"sender_id": None, "message_available": False}
    db.execute.assert_awaited_once()


def test_mark_read_is_owner_scoped_and_idempotent() -> None:
    owner_id = uuid.uuid4()
    row = SimpleNamespace(
        id=uuid.uuid4(), type="message.received", payload={}, is_read=False,
        created_at=datetime.now(timezone.utc),
    )
    result = MagicMock()
    result.scalar_one_or_none.return_value = row
    db = MagicMock()
    db.execute = AsyncMock(return_value=result)
    db.commit = AsyncMock()

    first = run_immediate(NotificationService().mark_read(db, SimpleNamespace(id=owner_id), row.id))
    second = run_immediate(NotificationService().mark_read(db, SimpleNamespace(id=owner_id), row.id))

    assert first.is_read is second.is_read is True
    assert db.execute.await_count == 2
    assert all("notifications.user_id" in str(call.args[0]) for call in db.execute.await_args_list)
    assert db.commit.await_count == 2
