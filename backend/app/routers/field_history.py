"""Field history and timeline endpoints, nested under an owned field."""

import uuid

from fastapi import APIRouter, Query, status

from app.core.dependencies import DbSession, RequireFarmer
from app.schemas.common import PaginatedResponse
from app.schemas.field_history import (
    ActivityCreate,
    ActivityRead,
    CropCycleCreate,
    CropCycleRead,
    CropCycleUpdate,
    SoilObservationCreate,
    SoilObservationRead,
    TimelinePage,
    VoidRecord,
)
from app.services.field_history_service import field_history_service
from app.services.timeline_service import timeline_service

router = APIRouter()

PageNumber = Query(default=1, ge=1)
PageSize = Query(default=20, ge=1, le=100)


@router.get("/{field_id}/crop-cycles", response_model=PaginatedResponse[CropCycleRead])
async def list_cycles(field_id: uuid.UUID, user: RequireFarmer, db: DbSession, page: int = PageNumber, page_size: int = PageSize):
    return await field_history_service.list_cycles(db, user, field_id, page, page_size)


@router.post("/{field_id}/crop-cycles", response_model=CropCycleRead, status_code=status.HTTP_201_CREATED)
async def create_cycle(field_id: uuid.UUID, payload: CropCycleCreate, user: RequireFarmer, db: DbSession):
    return await field_history_service.create_cycle(db, user, field_id, payload)


@router.get("/{field_id}/crop-cycles/{cycle_id}", response_model=CropCycleRead)
async def get_cycle(field_id: uuid.UUID, cycle_id: uuid.UUID, user: RequireFarmer, db: DbSession):
    return await field_history_service.get_cycle(db, user, field_id, cycle_id)


@router.patch("/{field_id}/crop-cycles/{cycle_id}", response_model=CropCycleRead)
async def update_cycle(field_id: uuid.UUID, cycle_id: uuid.UUID, payload: CropCycleUpdate, user: RequireFarmer, db: DbSession):
    return await field_history_service.update_cycle(db, user, field_id, cycle_id, payload)


@router.get("/{field_id}/soil-observations", response_model=PaginatedResponse[SoilObservationRead])
async def list_soil(field_id: uuid.UUID, user: RequireFarmer, db: DbSession, page: int = PageNumber, page_size: int = PageSize):
    return await field_history_service.list_soil(db, user, field_id, page, page_size)


@router.post("/{field_id}/soil-observations", response_model=SoilObservationRead, status_code=status.HTTP_201_CREATED)
async def create_soil(field_id: uuid.UUID, payload: SoilObservationCreate, user: RequireFarmer, db: DbSession):
    return await field_history_service.create_soil(db, user, field_id, payload)


@router.post("/{field_id}/soil-observations/{record_id}/void", response_model=SoilObservationRead)
async def void_soil(field_id: uuid.UUID, record_id: uuid.UUID, payload: VoidRecord, user: RequireFarmer, db: DbSession):
    return await field_history_service.void_soil(db, user, field_id, record_id, payload)


@router.get("/{field_id}/activities", response_model=PaginatedResponse[ActivityRead])
async def list_activities(field_id: uuid.UUID, user: RequireFarmer, db: DbSession, page: int = PageNumber, page_size: int = PageSize):
    return await field_history_service.list_activities(db, user, field_id, page, page_size)


@router.post("/{field_id}/activities", response_model=ActivityRead, status_code=status.HTTP_201_CREATED)
async def create_activity(field_id: uuid.UUID, payload: ActivityCreate, user: RequireFarmer, db: DbSession):
    return await field_history_service.create_activity(db, user, field_id, payload)


@router.post("/{field_id}/activities/{record_id}/void", response_model=ActivityRead)
async def void_activity(field_id: uuid.UUID, record_id: uuid.UUID, payload: VoidRecord, user: RequireFarmer, db: DbSession):
    return await field_history_service.void_activity(db, user, field_id, record_id, payload)


@router.get("/{field_id}/timeline", response_model=TimelinePage)
async def timeline(
    field_id: uuid.UUID,
    user: RequireFarmer,
    db: DbSession,
    cursor: str | None = Query(default=None, max_length=300),
    limit: int = Query(default=20, ge=1, le=100),
):
    return await timeline_service.get(db, user, field_id, cursor, limit)
