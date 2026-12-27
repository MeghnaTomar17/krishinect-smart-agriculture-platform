"""Read-only prediction history DTOs."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class PredictionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: uuid.UUID
    field_id: uuid.UUID | None
    crop_cycle_id: uuid.UUID | None
    module_id: str
    prediction_type: str
    model_version: str
    input_snapshot: dict[str, Any]
    result: dict[str, Any]
    confidence: float | None
    explanation: dict[str, Any] | None
    limitation: str
    created_at: datetime
