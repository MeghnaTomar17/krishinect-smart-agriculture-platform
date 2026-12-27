"""Purchase inquiry DTOs."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.field import StrictModel

InquiryStatus = Literal["pending", "responded", "declined", "withdrawn", "closed"]


class InquiryCreate(StrictModel):
    listing_id: uuid.UUID
    quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=2, allow_inf_nan=False)
    proposed_price: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2, allow_inf_nan=False)
    note: str | None = Field(default=None, max_length=2000)
    pickup_timeframe: str | None = Field(default=None, max_length=128)


class InquiryRespond(StrictModel):
    message: str = Field(min_length=1, max_length=2000)
    decline: bool = False


class InquiryRead(BaseModel):
    id: uuid.UUID
    listing_id: uuid.UUID
    listing_title: str
    quantity: Decimal
    unit: str
    proposed_price: Decimal | None
    asking_price: Decimal
    note: str | None
    pickup_timeframe: str | None
    status: InquiryStatus
    farmer_response: str | None
    responded_at: datetime | None
    created_at: datetime
    updated_at: datetime
    counterpart_user_id: uuid.UUID
    counterpart_name: str
