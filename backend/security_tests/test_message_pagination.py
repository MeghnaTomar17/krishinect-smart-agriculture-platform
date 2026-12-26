"""Database-independent checks for message query count and cursor semantics."""

import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException
from sqlalchemy.dialects import postgresql

from app.core.constants import MessageStatus
from app.services.message_service import MessageService
from security_tests.async_helpers import run_immediate


def _message(message_id: uuid.UUID, sender_id: uuid.UUID, recipient_id: uuid.UUID, created_at: datetime):
    return SimpleNamespace(
        id=message_id,
        sender_id=sender_id,
        recipient_id=recipient_id,
        listing_id=None,
        body=f"Message at {created_at.isoformat()}",
        status=MessageStatus.SENT,
        created_at=created_at,
    )


def test_thread_summaries_use_a_single_batched_query() -> None:
    current_user_id = uuid.uuid4()
    other_user_id = uuid.uuid4()
    created_at = datetime.now(timezone.utc)
    row = (
        _message(uuid.uuid4(), other_user_id, current_user_id, created_at),
        other_user_id,
        "Farmer Name",
        2,
        "Tomatoes",
    )
    result = MagicMock()
    result.all.return_value = [row]
    db = MagicMock()
    db.execute = AsyncMock(return_value=result)

    summaries = run_immediate(MessageService().list_threads(db, SimpleNamespace(id=current_user_id)))

    assert len(summaries) == 1
    assert summaries[0].other_user_name == "Farmer Name"
    assert summaries[0].unread_count == 2
    db.execute.assert_awaited_once()
    statement = db.execute.await_args.args[0]
    compiled = str(statement.compile(dialect=postgresql.dialect()))
    assert "row_number() OVER" in compiled
    assert "thread_unread_counts" in compiled


def test_conversation_cursor_returns_ordered_page_and_uses_two_queries() -> None:
    current_user_id = uuid.uuid4()
    other_user_id = uuid.uuid4()
    newest = datetime.now(timezone.utc)
    timestamps = [newest - timedelta(minutes=i) for i in range(3)]
    rows = [
        (_message(uuid.uuid4(), other_user_id, current_user_id, timestamps[index]), "Farmer", "Buyer")
        for index in range(3)
    ]
    update_result = MagicMock()
    read_result = MagicMock()
    read_result.all.return_value = rows
    db = MagicMock()
    db.execute = AsyncMock(side_effect=[update_result, read_result])
    db.commit = AsyncMock()

    page = run_immediate(
        MessageService().list_conversation(
            db,
            SimpleNamespace(id=current_user_id),
            other_user_id,
            limit=2,
            before_created_at=newest + timedelta(minutes=1),
            before_id=uuid.uuid4(),
        )
    )

    assert [item.created_at for item in page.messages] == [timestamps[1], timestamps[0]]
    assert page.has_more is True
    assert page.next_before_created_at == timestamps[1]
    assert page.next_before_id == rows[1][0].id
    assert db.execute.await_count == 2
    db.commit.assert_awaited_once()
    statement = db.execute.await_args_list[1].args[0]
    compiled = str(statement.compile(dialect=postgresql.dialect()))
    assert "created_at <" in compiled
    assert "messages.id <" in compiled


def test_conversation_rejects_incomplete_cursor_before_database_access() -> None:
    db = MagicMock()
    db.execute = AsyncMock()
    with pytest.raises(HTTPException) as raised:
        run_immediate(
            MessageService().list_conversation(
                db,
                SimpleNamespace(id=uuid.uuid4()),
                uuid.uuid4(),
                before_created_at=datetime.now(timezone.utc),
            )
        )
    assert raised.value.status_code == 400
    db.execute.assert_not_awaited()
