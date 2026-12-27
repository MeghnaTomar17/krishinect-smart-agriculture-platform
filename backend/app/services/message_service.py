"""Buyer-farmer messaging service."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy import and_, case, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased, selectinload

from app.core.constants import ListingStatus, MessageStatus, UserRole
from app.models.buyer import Buyer
from app.models.crop_listing import CropListing
from app.models.farmer import Farmer
from app.models.message import Message
from app.models.notification import Notification
from app.models.user import User
from app.schemas.message import ConversationSummary, MessageCreate, MessageRead
from app.services.notification_service import notification_service


@dataclass(frozen=True)
class ConversationPage:
    messages: list[MessageRead]
    has_more: bool
    next_before_created_at: datetime | None
    next_before_id: uuid.UUID | None


class MessageService:
    async def send_message(
        self,
        db: AsyncSession,
        user: User,
        payload: MessageCreate,
    ) -> MessageRead:
        recipient_id = payload.recipient_id
        listing_id = payload.listing_id

        if listing_id is not None:
            listing = await self._get_listing_with_farmer(db, listing_id)
            if user.role == UserRole.BUYER and (
                listing.status != ListingStatus.ACTIVE or listing.hidden_at is not None
            ):
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found")
            farmer_user_id = listing.farmer.user_id
            if user.role == UserRole.BUYER:
                recipient_id = farmer_user_id
            elif recipient_id is None:
                recipient_id = farmer_user_id

        if recipient_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="recipient_id or listing_id is required",
            )
        if recipient_id == user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot message yourself",
            )

        recipient = await self._get_user_by_id(db, recipient_id)
        if recipient is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipient not found")

        message = Message(
            sender_id=user.id,
            recipient_id=recipient_id,
            listing_id=listing_id,
            body=payload.body.strip(),
            status=MessageStatus.SENT,
        )
        db.add(message)
        await db.flush()
        notification_service.create_message_received(db, message, user)
        await db.commit()
        return await self._to_message_read(db, message.id)

    async def list_threads(self, db: AsyncSession, user: User) -> list[ConversationSummary]:
        other_user_id = case(
            (Message.sender_id == user.id, Message.recipient_id),
            else_=Message.sender_id,
        )
        ranked = (
            select(
                Message.id.label("message_id"),
                other_user_id.label("other_user_id"),
                func.row_number()
                .over(
                    partition_by=other_user_id,
                    order_by=(Message.created_at.desc(), Message.id.desc()),
                )
                .label("row_number"),
            )
            .where(or_(Message.sender_id == user.id, Message.recipient_id == user.id))
            .cte("ranked_message_threads")
        )
        unread_counts = (
            select(Message.sender_id.label("other_user_id"), func.count().label("unread_count"))
            .where(
                Message.recipient_id == user.id,
                Message.status == MessageStatus.SENT,
            )
            .group_by(Message.sender_id)
            .subquery("thread_unread_counts")
        )
        other_user = aliased(User, name="other_user")
        result = await db.execute(
            select(
                Message,
                other_user.id,
                func.coalesce(Farmer.display_name, Buyer.display_name, other_user.email),
                func.coalesce(unread_counts.c.unread_count, 0),
                CropListing.title,
            )
            .join(ranked, Message.id == ranked.c.message_id)
            .join(other_user, other_user.id == ranked.c.other_user_id)
            .outerjoin(Farmer, Farmer.user_id == other_user.id)
            .outerjoin(Buyer, Buyer.user_id == other_user.id)
            .outerjoin(unread_counts, unread_counts.c.other_user_id == other_user.id)
            .outerjoin(CropListing, CropListing.id == Message.listing_id)
            .where(ranked.c.row_number == 1)
            .order_by(Message.created_at.desc(), Message.id.desc())
        )
        return [
            ConversationSummary(
                other_user_id=other_user_id,
                other_user_name=display_name,
                last_message=message.body,
                last_message_at=message.created_at,
                unread_count=int(unread_count),
                listing_id=message.listing_id,
                listing_title=listing_title,
            )
            for message, other_user_id, display_name, unread_count, listing_title in result.all()
        ]

    async def list_conversation(
        self,
        db: AsyncSession,
        user: User,
        with_user_id: uuid.UUID,
        *,
        limit: int = 50,
        before_created_at: datetime | None = None,
        before_id: uuid.UUID | None = None,
    ) -> ConversationPage:
        if with_user_id == user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid conversation partner",
            )

        if (before_created_at is None) != (before_id is None):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid conversation cursor",
            )

        read_result = await db.execute(
            update(Message)
            .where(
                Message.sender_id == with_user_id,
                Message.recipient_id == user.id,
                Message.status == MessageStatus.SENT,
            )
            .values(status=MessageStatus.READ)
            .returning(Message.id)
            .execution_options(synchronize_session=False)
        )
        read_message_ids = [str(message_id) for message_id in read_result.scalars().all()]
        if read_message_ids:
            await db.execute(
                update(Notification)
                .where(
                    Notification.user_id == user.id,
                    Notification.type == "message.received",
                    Notification.payload["message_id"].astext.in_(read_message_ids),
                )
                .values(is_read=True)
            )
        await db.commit()

        query = self._message_read_statement().where(
            or_(
                and_(Message.sender_id == user.id, Message.recipient_id == with_user_id),
                and_(Message.sender_id == with_user_id, Message.recipient_id == user.id),
            )
        )
        if before_created_at is not None and before_id is not None:
            query = query.where(
                or_(
                    Message.created_at < before_created_at,
                    and_(Message.created_at == before_created_at, Message.id < before_id),
                )
            )
        query = query.order_by(Message.created_at.desc(), Message.id.desc()).limit(limit + 1)
        result = await db.execute(query)
        rows = result.all()
        has_more = len(rows) > limit
        page_rows = rows[:limit]
        cursor_message = page_rows[-1][0] if has_more and page_rows else None
        return ConversationPage(
            messages=[self._message_read_from_row(row) for row in reversed(page_rows)],
            has_more=has_more,
            next_before_created_at=cursor_message.created_at if cursor_message else None,
            next_before_id=cursor_message.id if cursor_message else None,
        )

    async def mark_read(
        self,
        db: AsyncSession,
        user: User,
        message_id: uuid.UUID,
    ) -> MessageRead:
        result = await db.execute(select(Message).where(Message.id == message_id))
        message = result.scalar_one_or_none()
        if message is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")
        if message.recipient_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your message")
        message.status = MessageStatus.READ
        await db.execute(
            update(Notification)
            .where(
                Notification.user_id == user.id,
                Notification.type == "message.received",
                Notification.payload["message_id"].astext == str(message.id),
            )
            .values(is_read=True)
        )
        await db.commit()
        return await self._to_message_read(db, message.id)

    def _message_read_statement(self):
        sender = aliased(User, name="sender_user")
        recipient = aliased(User, name="recipient_user")
        sender_farmer = aliased(Farmer, name="sender_farmer")
        recipient_farmer = aliased(Farmer, name="recipient_farmer")
        sender_buyer = aliased(Buyer, name="sender_buyer")
        recipient_buyer = aliased(Buyer, name="recipient_buyer")
        return (
            select(
                Message,
                func.coalesce(sender_farmer.display_name, sender_buyer.display_name, sender.email),
                func.coalesce(recipient_farmer.display_name, recipient_buyer.display_name, recipient.email),
            )
            .join(sender, sender.id == Message.sender_id)
            .join(recipient, recipient.id == Message.recipient_id)
            .outerjoin(sender_farmer, sender_farmer.user_id == sender.id)
            .outerjoin(recipient_farmer, recipient_farmer.user_id == recipient.id)
            .outerjoin(sender_buyer, sender_buyer.user_id == sender.id)
            .outerjoin(recipient_buyer, recipient_buyer.user_id == recipient.id)
        )

    @staticmethod
    def _message_read_from_row(row) -> MessageRead:
        message, sender_name, recipient_name = row
        return MessageRead(
            id=message.id,
            sender_id=message.sender_id,
            recipient_id=message.recipient_id,
            listing_id=message.listing_id,
            body=message.body,
            status=message.status,
            created_at=message.created_at,
            sender_name=sender_name,
            recipient_name=recipient_name,
        )

    async def _to_message_read(self, db: AsyncSession, message_id: uuid.UUID) -> MessageRead:
        result = await db.execute(self._message_read_statement().where(Message.id == message_id))
        return self._message_read_from_row(result.one())

    async def _get_listing_with_farmer(
        self,
        db: AsyncSession,
        listing_id: uuid.UUID,
    ) -> CropListing:
        result = await db.execute(
            select(CropListing)
            .options(selectinload(CropListing.farmer))
            .where(CropListing.id == listing_id)
        )
        listing = result.scalar_one_or_none()
        if listing is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found")
        return listing

    async def _get_user_by_id(self, db: AsyncSession, user_id: uuid.UUID) -> User | None:
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()


message_service = MessageService()
