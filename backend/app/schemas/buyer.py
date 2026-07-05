"""Buyer profile schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class BuyerProfileRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    display_name: str
    organization: str | None
    phone: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class BuyerProfileUpdate(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=255)
    organization: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=32)
