"""Farm and field endpoints. Every operation is farmer-only and owner-scoped."""

import uuid

from fastapi import APIRouter, Query, status

from app.core.dependencies import DbSession, RequireFarmer
from app.schemas.common import PaginatedResponse
from app.schemas.field import (
    FarmCreate,
    FarmRead,
    FarmUpdate,
    FieldCreate,
    FieldRead,
    FieldRevisionRead,
    FieldUpdate,
)
from app.services.field_service import field_service

farms_router = APIRouter()
fields_router = APIRouter()


@farms_router.get("", response_model=PaginatedResponse[FarmRead])
async def list_farms(
    user: RequireFarmer,
    db: DbSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    include_archived: bool = False,
):
    return await field_service.list_farms(db, user, page, page_size, include_archived)


@farms_router.post("", response_model=FarmRead, status_code=status.HTTP_201_CREATED)
async def create_farm(payload: FarmCreate, user: RequireFarmer, db: DbSession):
    return await field_service.create_farm(db, user, payload)


@farms_router.get("/{farm_id}", response_model=FarmRead)
async def get_farm(farm_id: uuid.UUID, user: RequireFarmer, db: DbSession):
    return await field_service.get_farm(db, user, farm_id)


@farms_router.patch("/{farm_id}", response_model=FarmRead)
async def update_farm(farm_id: uuid.UUID, payload: FarmUpdate, user: RequireFarmer, db: DbSession):
    return await field_service.update_farm(db, user, farm_id, payload)


@farms_router.post("/{farm_id}/archive", response_model=FarmRead)
async def archive_farm(farm_id: uuid.UUID, user: RequireFarmer, db: DbSession):
    return await field_service.set_farm_archived(db, user, farm_id, True)


@farms_router.post("/{farm_id}/restore", response_model=FarmRead)
async def restore_farm(farm_id: uuid.UUID, user: RequireFarmer, db: DbSession):
    return await field_service.set_farm_archived(db, user, farm_id, False)


@fields_router.get("", response_model=PaginatedResponse[FieldRead])
async def list_fields(
    user: RequireFarmer,
    db: DbSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    farm_id: uuid.UUID | None = None,
    include_archived: bool = False,
):
    return await field_service.list_fields(db, user, page, page_size, farm_id, include_archived)


@fields_router.post("", response_model=FieldRead, status_code=status.HTTP_201_CREATED)
async def create_field(payload: FieldCreate, user: RequireFarmer, db: DbSession):
    return await field_service.create_field(db, user, payload)


@fields_router.get("/{field_id}", response_model=FieldRead)
async def get_field(field_id: uuid.UUID, user: RequireFarmer, db: DbSession):
    return await field_service.get_field(db, user, field_id)


@fields_router.patch("/{field_id}", response_model=FieldRead)
async def update_field(field_id: uuid.UUID, payload: FieldUpdate, user: RequireFarmer, db: DbSession):
    return await field_service.update_field(db, user, field_id, payload)


@fields_router.post("/{field_id}/archive", response_model=FieldRead)
async def archive_field(field_id: uuid.UUID, user: RequireFarmer, db: DbSession):
    return await field_service.set_field_archived(db, user, field_id, True)


@fields_router.post("/{field_id}/restore", response_model=FieldRead)
async def restore_field(field_id: uuid.UUID, user: RequireFarmer, db: DbSession):
    return await field_service.set_field_archived(db, user, field_id, False)


@fields_router.get("/{field_id}/revisions", response_model=PaginatedResponse[FieldRevisionRead])
async def list_revisions(
    field_id: uuid.UUID,
    user: RequireFarmer,
    db: DbSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    return await field_service.list_revisions(db, user, field_id, page, page_size)
