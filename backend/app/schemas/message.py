"""Messaging DTOs."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.core.constants import MessageStatus


class MessageCreate(BaseModel):
    body: str = Field(min_length=1, max_length=5000)
    recipient_id: uuid.UUID | None = None
    listing_id: uuid.UUID | None = None

    @field_validator("body")
    @classmethod
    def strip_message_body(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message cannot be blank")
        return value


class MessageRead(BaseModel):
    id: uuid.UUID
    sender_id: uuid.UUID
    recipient_id: uuid.UUID
    listing_id: uuid.UUID | None
    body: str
    status: MessageStatus
    created_at: datetime
    sender_name: str | None = None
    recipient_name: str | None = None

    model_config = {"from_attributes": True}


class ConversationSummary(BaseModel):
    other_user_id: uuid.UUID
    other_user_name: str
    last_message: str
    last_message_at: datetime
    unread_count: int
    listing_id: uuid.UUID | None = None
    listing_title: str | None = None
