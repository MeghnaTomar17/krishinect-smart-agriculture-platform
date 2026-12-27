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


@pytest.mark.asyncio
async def test_conversation_http_cursor_roundtrip_with_identical_timestamps() -> None:
    """Exercise the real HTTP route and SQL statement with in-memory DB rows."""
    from httpx import ASGITransport, AsyncClient
    from app.core.dependencies import get_current_user, get_db
    from app.main import app

    current_user_id, other_user_id = uuid.uuid4(), uuid.uuid4()
    instant = datetime(2025, 1, 1, 12, 0, 0, 123456, tzinfo=timezone.utc)
    ids = [uuid.UUID(int=i) for i in range(1, 6)]
    rows = [(_message(message_id, other_user_id, current_user_id, instant), "Farmer", "Buyer") for message_id in ids]

    def read_result(page_rows):
        result = MagicMock()
        result.all.return_value = page_rows
        return result

    update_result = MagicMock()
    update_result.scalars.return_value.all.return_value = []
    db = MagicMock()
    # Simulate the database's DESC query result including the one-row lookahead.
    db.execute = AsyncMock(side_effect=[
        update_result, read_result([rows[4], rows[3], rows[2]]),
        update_result, read_result([rows[2], rows[1], rows[0]]),
        update_result, read_result([rows[0]]),
    ])
    db.commit = AsyncMock()

    async def override_user():
        return SimpleNamespace(id=current_user_id)

    async def override_db():
        yield db

    app.dependency_overrides[get_current_user] = override_user
    app.dependency_overrides[get_db] = override_db
    try:
        endpoint = f"/api/v1/messages/with/{other_user_id}"
        async with app.router.lifespan_context(app), AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            first = await client.get(endpoint, params={"limit": 2})
            assert first.status_code == 200
            assert [r["id"] for r in first.json()] == [str(ids[3]), str(ids[4])]
            assert first.headers["x-has-more"] == "true"
            assert first.headers["x-next-before-id"] == str(ids[3])
            assert datetime.fromisoformat(first.headers["x-next-before-created-at"]) == instant
            assert datetime.fromisoformat(first.json()[0]["created_at"]) == instant
            middle = await client.get(endpoint, params={
                "limit": 2,
                "before_created_at": first.headers["x-next-before-created-at"],
                "before_id": first.headers["x-next-before-id"],
            })
            assert middle.status_code == 200
            assert [r["id"] for r in middle.json()] == [str(ids[1]), str(ids[2])]
            assert middle.headers["x-has-more"] == "true"
            assert middle.headers["x-next-before-id"] == str(ids[1])
            assert datetime.fromisoformat(middle.headers["x-next-before-created-at"]) == instant
            oldest = await client.get(endpoint, params={
                "limit": 2,
                "before_created_at": middle.headers["x-next-before-created-at"],
                "before_id": middle.headers["x-next-before-id"],
            })
            assert oldest.status_code == 200
            assert oldest.headers["x-has-more"] == "false"
            assert "x-next-before-id" not in oldest.headers
            assert "x-next-before-created-at" not in oldest.headers
            assert [r["id"] for r in oldest.json() + middle.json() + first.json()] == [str(i) for i in ids]
    finally:
        app.dependency_overrides.pop(get_current_user, None)
        app.dependency_overrides.pop(get_db, None)

    assert db.execute.await_count == 6
    for call_index, cursor in [(3, ids[3]), (5, ids[1])]:
        statement = db.execute.await_args_list[call_index].args[0]
        compiled = statement.compile(dialect=postgresql.dialect())
        sql = str(compiled)
        assert "ORDER BY messages.created_at DESC, messages.id DESC" in sql
        assert "messages.created_at <" in sql and "messages.created_at =" in sql and "messages.id <" in sql
        assert "messages.sender_id =" in sql and "messages.recipient_id =" in sql
        assert current_user_id in compiled.params.values() and other_user_id in compiled.params.values()
        assert instant in compiled.params.values() and cursor in compiled.params.values()
        assert 3 in compiled.params.values()  # page limit + one lookahead
