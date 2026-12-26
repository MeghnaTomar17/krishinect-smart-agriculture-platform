"""User DTOs."""

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr

from app.core.constants import UserRole


class UserRead(BaseModel):
    id: uuid.UUID
    email: EmailStr
    role: UserRole
    is_active: bool
    created_at: datetime
    email_verified_at: datetime | None = None

    model_config = {"from_attributes": True}
