"""Read-only prediction history. Records are written by the server only."""

import uuid
from typing import Literal

from fastapi import APIRouter, Query

from app.core.dependencies import DbSession, RequireFarmer
from app.schemas.common import PaginatedResponse
from app.schemas.prediction import PredictionRead
from app.services import prediction_history

router = APIRouter()


@router.get("", response_model=PaginatedResponse[PredictionRead])
async def list_predictions(
    user: RequireFarmer,
    db: DbSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    field_id: uuid.UUID | None = None,
    module_id: Literal["M01", "M02", "M03", "M04", "M05"] | None = None,
):
    return await prediction_history.list_predictions(db, user, page, page_size, field_id, module_id)


@router.get("/{record_id}", response_model=PredictionRead)
async def get_prediction(record_id: uuid.UUID, user: RequireFarmer, db: DbSession):
    return await prediction_history.get_prediction(db, user, record_id)
