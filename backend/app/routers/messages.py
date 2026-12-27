"""Internal messaging endpoints."""

import uuid
from datetime import datetime

from fastapi import APIRouter, Query, Response, status

from app.core.dependencies import CurrentUser, DbSession
from app.schemas.message import ConversationSummary, MessageCreate, MessageRead
from app.services.auth_rate_limiter import enforce_rate_limit
from app.services.message_service import message_service

router = APIRouter()


@router.post("", response_model=MessageRead, status_code=status.HTTP_201_CREATED)
async def send_message(
    payload: MessageCreate,
    user: CurrentUser,
    db: DbSession,
) -> MessageRead:
    await enforce_rate_limit(db, scope="message", identity=str(user.id), limit=60, window_seconds=60)
    return await message_service.send_message(db, user, payload)


@router.get("/threads", response_model=list[ConversationSummary])
async def list_threads(user: CurrentUser, db: DbSession) -> list[ConversationSummary]:
    return await message_service.list_threads(db, user)


@router.get("/with/{other_user_id}", response_model=list[MessageRead])
async def get_conversation(
    other_user_id: uuid.UUID,
    user: CurrentUser,
    db: DbSession,
    response: Response,
    limit: int = Query(default=50, ge=1, le=100),
    before_created_at: datetime | None = None,
    before_id: uuid.UUID | None = None,
) -> list[MessageRead]:
    page = await message_service.list_conversation(
        db,
        user,
        other_user_id,
        limit=limit,
        before_created_at=before_created_at,
        before_id=before_id,
    )
    response.headers["X-Has-More"] = str(page.has_more).lower()
    if page.has_more and page.next_before_created_at and page.next_before_id:
        response.headers["X-Next-Before-Created-At"] = page.next_before_created_at.isoformat()
        response.headers["X-Next-Before-Id"] = str(page.next_before_id)
    return page.messages


@router.patch("/{message_id}/read", response_model=MessageRead)
async def mark_message_read(
    message_id: uuid.UUID,
    user: CurrentUser,
    db: DbSession,
) -> MessageRead:
    return await message_service.mark_read(db, user, message_id)
