"""Recipient-scoped in-app notification endpoints."""

import uuid

from fastapi import APIRouter, Query, Response

from app.core.dependencies import CurrentUser, DbSession
from app.schemas.notification import NotificationRead
from app.services.notification_service import notification_service

router = APIRouter()


@router.get("", response_model=list[NotificationRead])
async def list_notifications(
    user: CurrentUser,
    db: DbSession,
    response: Response,
    unread_only: bool = False,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[NotificationRead]:
    page = await notification_service.list_for_user(
        db, user, unread_only=unread_only, limit=limit, offset=offset
    )
    response.headers["X-Has-More"] = str(page.has_more).lower()
    return page.items


@router.get("/unread-count")
async def unread_notification_count(user: CurrentUser, db: DbSession) -> dict[str, int]:
    return {"unread_count": await notification_service.unread_count(db, user)}


@router.patch("/read-all")
async def mark_all_notifications_read(user: CurrentUser, db: DbSession) -> dict[str, int]:
    return {"updated_count": await notification_service.mark_all_read(db, user)}


@router.patch("/{notification_id}/read", response_model=NotificationRead)
async def mark_notification_read(
    notification_id: uuid.UUID,
    user: CurrentUser,
    db: DbSession,
) -> NotificationRead:
    return await notification_service.mark_read(db, user, notification_id)
