"""Farmer profile schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class FarmerProfileRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    display_name: str
    phone: str | None
    district: str | None
    state: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class FarmerProfileUpdate(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=255)
    phone: str | None = Field(default=None, max_length=32)
    district: str | None = Field(default=None, max_length=128)
    state: str | None = Field(default=None, max_length=128)


class FarmerStatsRead(BaseModel):
    listings_count: int
    active_listings_count: int
