"""Message/notification transaction boundary checks using immediate async mocks."""

import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException

from app.schemas.message import MessageCreate
from app.services.message_service import MessageService
from security_tests.async_helpers import run_immediate


def test_message_and_notification_share_the_callers_commit(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services import message_service as service_module

    sender_id, recipient_id, message_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    sender = SimpleNamespace(id=sender_id)
    recipient = SimpleNamespace(id=recipient_id)
    db = MagicMock()
    db.flush = AsyncMock()
    db.commit = AsyncMock()
    service = MessageService()
    monkeypatch.setattr(service, "_get_user_by_id", AsyncMock(return_value=recipient))
    monkeypatch.setattr(service, "_to_message_read", AsyncMock(return_value=SimpleNamespace(id=message_id)))
    stage_notification = MagicMock()
    monkeypatch.setattr(service_module.notification_service, "create_message_received", stage_notification)

    result = run_immediate(service.send_message(db, sender, MessageCreate(body=" hello ", recipient_id=recipient_id)))

    assert result.id == message_id
    db.add.assert_called_once()
    assert db.add.call_args.args[0].body == "hello"
    db.flush.assert_awaited_once()
    stage_notification.assert_called_once_with(db, db.add.call_args.args[0], sender)
    db.commit.assert_awaited_once()


def test_message_flush_failure_never_stages_an_orphan_notification(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services import message_service as service_module

    sender_id, recipient_id = uuid.uuid4(), uuid.uuid4()
    sender = SimpleNamespace(id=sender_id)
    recipient = SimpleNamespace(id=recipient_id)
    db = MagicMock()
    db.flush = AsyncMock(side_effect=RuntimeError("flush failed"))
    db.commit = AsyncMock()
    service = MessageService()
    monkeypatch.setattr(service, "_get_user_by_id", AsyncMock(return_value=recipient))
    stage_notification = MagicMock()
    monkeypatch.setattr(service_module.notification_service, "create_message_received", stage_notification)

    with pytest.raises(RuntimeError, match="flush failed"):
        run_immediate(service.send_message(db, sender, MessageCreate(body="hello", recipient_id=recipient_id)))

    stage_notification.assert_not_called()
    db.commit.assert_not_awaited()


def test_sender_cannot_create_a_self_conversation_notification() -> None:
    user_id = uuid.uuid4()
    db = MagicMock()
    service = MessageService()
    with pytest.raises(HTTPException) as raised:
        run_immediate(
            service.send_message(
                db,
                SimpleNamespace(id=user_id),
                MessageCreate(body="hello", recipient_id=user_id),
            )
        )
    assert raised.value.status_code == 400
    db.add.assert_not_called()
    db.flush.assert_not_called()
