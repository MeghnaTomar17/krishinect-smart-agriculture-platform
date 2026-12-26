"""In-app notification event persistence and recipient operations."""

import uuid
from dataclasses import dataclass

from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.message import Message
from app.models.notification import Notification
from app.models.user import User
from app.schemas.notification import NotificationRead


@dataclass(frozen=True)
class NotificationPage:
    items: list[NotificationRead]
    has_more: bool


class NotificationService:
    def create_message_received(self, db: AsyncSession, message: Message, sender: User) -> None:
        """Stage an event in the caller's transaction; do not commit independently."""
        db.add(
            Notification(
                user_id=message.recipient_id,
                type="message.received",
                payload={
                    "message_id": str(message.id),
                    "sender_id": str(sender.id),
                    "listing_id": str(message.listing_id) if message.listing_id else None,
                },
                is_read=False,
            )
        )

    async def list_for_user(
        self,
        db: AsyncSession,
        user: User,
        *,
        unread_only: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> NotificationPage:
        query = select(Notification).where(Notification.user_id == user.id)
        if unread_only:
            query = query.where(Notification.is_read.is_(False))
        result = await db.execute(
            query.order_by(Notification.created_at.desc(), Notification.id.desc())
            .offset(offset)
            .limit(limit + 1)
        )
        fetched_rows = result.scalars().all()
        has_more = len(fetched_rows) > limit
        rows = fetched_rows[:limit]
        message_ids: set[uuid.UUID] = set()
        for row in rows:
            if row.type != "message.received":
                continue
            try:
                payload = row.payload if isinstance(row.payload, dict) else {}
                message_ids.add(uuid.UUID(str(payload.get("message_id", ""))))
            except (ValueError, TypeError, AttributeError):
                continue

        # Validate all message references in one batched query. Besides handling
        # deleted messages, this prevents a stale/forged sender_id from redirecting
        # a recipient to an unrelated conversation.
        sender_by_message: dict[uuid.UUID, uuid.UUID] = {}
        if message_ids:
            messages = await db.execute(
                select(Message.id, Message.sender_id).where(
                    Message.id.in_(message_ids), Message.recipient_id == user.id
                )
            )
            sender_by_message = {message_id: sender_id for message_id, sender_id in messages.all()}

        notifications: list[NotificationRead] = []
        for row in rows:
            payload = row.payload if isinstance(row.payload, dict) else {}
            item = NotificationRead(
                id=row.id,
                type=row.type,
                payload=payload,
                is_read=row.is_read,
                created_at=row.created_at,
            )
            if item.type == "message.received":
                try:
                    message_id = uuid.UUID(str(item.payload.get("message_id", "")))
                except (ValueError, TypeError, AttributeError):
                    message_id = None
                actual_sender = sender_by_message.get(message_id) if message_id else None
                item.payload = {
                    **item.payload,
                    "sender_id": str(actual_sender) if actual_sender else None,
                    "message_available": actual_sender is not None,
                }
            notifications.append(item)
        return NotificationPage(items=notifications, has_more=has_more)

    async def unread_count(self, db: AsyncSession, user: User) -> int:
        result = await db.execute(
            select(func.count(Notification.id)).where(
                Notification.user_id == user.id, Notification.is_read.is_(False)
            )
        )
        return int(result.scalar_one())

    async def mark_read(self, db: AsyncSession, user: User, notification_id: uuid.UUID) -> NotificationRead:
        result = await db.execute(
            select(Notification).where(Notification.id == notification_id, Notification.user_id == user.id)
        )
        notification = result.scalar_one_or_none()
        if notification is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
        notification.is_read = True
        await db.commit()
        return NotificationRead.model_validate(notification)

    async def mark_all_read(self, db: AsyncSession, user: User) -> int:
        result = await db.execute(
            update(Notification)
            .where(Notification.user_id == user.id, Notification.is_read.is_(False))
            .values(is_read=True)
        )
        await db.commit()
        return int(result.rowcount or 0)


notification_service = NotificationService()
