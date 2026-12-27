"""Owner-scoped farm and field operations."""

import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.farm import Farm
from app.models.farm_location import FarmLocation
from app.models.field_geometry_revision import FieldGeometryRevision
from app.models.user import User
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
from app.services.field_access import get_farmer_for_user, get_owned_farm, get_owned_field, save_boundary
from app.utils.geo_utils import geojson_geometry_to_element, geometry_to_geojson
from app.utils.pagination import build_paginated_response


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


def field_to_read(field: FarmLocation) -> FieldRead:
    geometry = geometry_to_geojson(field.geometry)
    if geometry["type"] != "Point":
        source = "boundary"
    else:
        source = "manual" if field.area_hectares is not None else None
    return FieldRead(
        id=field.id,
        farm_id=field.farm_id,
        name=field.name,
        notes=field.notes,
        geometry=geometry,
        area_sq_m=field.area_sq_m,
        area_hectares=(field.area_sq_m / 10_000 if field.area_sq_m is not None else field.area_hectares),
        area_source=source,
        revision=field.revision,
        created_at=field.created_at,
        updated_at=field.updated_at,
        archived_at=field.archived_at,
    )


class FieldService:
    # Farms

    async def list_farms(
        self, db: AsyncSession, user: User, page: int, page_size: int, include_archived: bool
    ) -> PaginatedResponse[FarmRead]:
        farmer = await get_farmer_for_user(db, user)
        filters = [Farm.farmer_id == farmer.id]
        if not include_archived:
            filters.append(Farm.archived_at.is_(None))
        total = await db.scalar(select(func.count(Farm.id)).where(*filters)) or 0
        farms = (
            await db.execute(
                select(Farm).where(*filters).order_by(Farm.created_at.desc(), Farm.id)
                .offset((page - 1) * page_size).limit(page_size)
            )
        ).scalars().all()
        counts = await self._active_field_counts(db, [farm.id for farm in farms])
        items = [self._farm_to_read(farm, counts.get(farm.id, 0)) for farm in farms]
        return PaginatedResponse[FarmRead](**build_paginated_response(items, total, page, page_size))

    async def get_farm(self, db: AsyncSession, user: User, farm_id: uuid.UUID) -> FarmRead:
        farmer = await get_farmer_for_user(db, user)
        return await self._read_farm(db, await get_owned_farm(db, farmer, farm_id))

    async def create_farm(self, db: AsyncSession, user: User, payload: FarmCreate) -> FarmRead:
        farmer = await get_farmer_for_user(db, user)
        farm = Farm(
            farmer_id=farmer.id,
            name=payload.name,
            locality=payload.locality,
            location=geojson_geometry_to_element(payload.location.model_dump()) if payload.location else None,
        )
        db.add(farm)
        await db.commit()
        await db.refresh(farm)
        return self._farm_to_read(farm, 0)

    async def update_farm(self, db: AsyncSession, user: User, farm_id: uuid.UUID, payload: FarmUpdate) -> FarmRead:
        farmer = await get_farmer_for_user(db, user)
        farm = await get_owned_farm(db, farmer, farm_id, lock=True)
        if farm.archived_at is not None:
            raise _conflict("Farm is archived")
        if "name" in payload.model_fields_set:
            farm.name = payload.name
        if "locality" in payload.model_fields_set:
            farm.locality = payload.locality
        if "location" in payload.model_fields_set:
            farm.location = (
                geojson_geometry_to_element(payload.location.model_dump()) if payload.location else None
            )
        await db.commit()
        await db.refresh(farm)
        return await self._read_farm(db, farm)

    async def set_farm_archived(self, db: AsyncSession, user: User, farm_id: uuid.UUID, archived: bool) -> FarmRead:
        farmer = await get_farmer_for_user(db, user)
        farm = await get_owned_farm(db, farmer, farm_id, lock=True)
        if archived:
            if (await self._active_field_counts(db, [farm.id])).get(farm.id):
                raise _conflict("Farm has active fields")
            farm.archived_at = farm.archived_at or datetime.now(timezone.utc)
        else:
            farm.archived_at = None
        await db.commit()
        await db.refresh(farm)
        return await self._read_farm(db, farm)

    # Fields

    async def list_fields(
        self,
        db: AsyncSession,
        user: User,
        page: int,
        page_size: int,
        farm_id: uuid.UUID | None,
        include_archived: bool,
    ) -> PaginatedResponse[FieldRead]:
        farmer = await get_farmer_for_user(db, user)
        filters = [FarmLocation.farmer_id == farmer.id]
        if farm_id is not None:
            await get_owned_farm(db, farmer, farm_id)
            filters.append(FarmLocation.farm_id == farm_id)
        if not include_archived:
            filters.append(FarmLocation.archived_at.is_(None))
        total = await db.scalar(select(func.count(FarmLocation.id)).where(*filters)) or 0
        fields = (
            await db.execute(
                select(FarmLocation).where(*filters).order_by(FarmLocation.created_at.desc(), FarmLocation.id)
                .offset((page - 1) * page_size).limit(page_size)
            )
        ).scalars().all()
        items = [field_to_read(field) for field in fields]
        return PaginatedResponse[FieldRead](**build_paginated_response(items, total, page, page_size))

    async def get_field(self, db: AsyncSession, user: User, field_id: uuid.UUID) -> FieldRead:
        farmer = await get_farmer_for_user(db, user)
        return field_to_read(await get_owned_field(db, farmer, field_id))

    async def create_field(self, db: AsyncSession, user: User, payload: FieldCreate) -> FieldRead:
        farmer = await get_farmer_for_user(db, user)
        if payload.farm_id is not None:
            await self._require_open_farm(db, farmer, payload.farm_id)
        geometry = payload.geometry.model_dump()
        field = FarmLocation(
            farmer_id=farmer.id,
            farm_id=payload.farm_id,
            name=payload.name,
            notes=payload.notes,
            revision=1,
            area_hectares=payload.area_hectares,
        )
        await save_boundary(db, field, geometry, user)
        await db.commit()
        await db.refresh(field)
        return field_to_read(field)

    async def update_field(
        self, db: AsyncSession, user: User, field_id: uuid.UUID, payload: FieldUpdate
    ) -> FieldRead:
        farmer = await get_farmer_for_user(db, user)
        field = await get_owned_field(db, farmer, field_id, lock=True, writable=True)
        if payload.revision != field.revision:
            raise _conflict("Field was changed elsewhere. Reload and try again")
        sent = payload.model_fields_set
        if "farm_id" in sent:
            if payload.farm_id is not None:
                await self._require_open_farm(db, farmer, payload.farm_id)
            field.farm_id = payload.farm_id
        if "name" in sent:
            field.name = payload.name
        if "notes" in sent:
            field.notes = payload.notes

        is_point = geometry_to_geojson(field.geometry)["type"] == "Point"
        becomes_point = payload.geometry.type == "Point" if payload.geometry else is_point
        if "area_hectares" in sent:
            if not becomes_point:
                raise HTTPException(status_code=422, detail="Boundary area is calculated from the polygon")
            field.area_hectares = payload.area_hectares
        if payload.geometry is not None:
            if becomes_point and not is_point and "area_hectares" not in sent:
                field.area_hectares = None
            field.revision = field.revision + 1
            await save_boundary(db, field, payload.geometry.model_dump(), user)
        await db.commit()
        await db.refresh(field)
        return field_to_read(field)

    async def set_field_archived(
        self, db: AsyncSession, user: User, field_id: uuid.UUID, archived: bool
    ) -> FieldRead:
        farmer = await get_farmer_for_user(db, user)
        field = await get_owned_field(db, farmer, field_id, lock=True)
        if archived:
            field.archived_at = field.archived_at or datetime.now(timezone.utc)
        else:
            if field.farm_id is not None:
                await self._require_open_farm(db, farmer, field.farm_id)
            field.archived_at = None
        await db.commit()
        await db.refresh(field)
        return field_to_read(field)

    async def list_revisions(
        self, db: AsyncSession, user: User, field_id: uuid.UUID, page: int, page_size: int
    ) -> PaginatedResponse[FieldRevisionRead]:
        farmer = await get_farmer_for_user(db, user)
        await get_owned_field(db, farmer, field_id)
        condition = FieldGeometryRevision.field_id == field_id
        total = await db.scalar(select(func.count(FieldGeometryRevision.id)).where(condition)) or 0
        rows = (
            await db.execute(
                select(FieldGeometryRevision).where(condition).order_by(FieldGeometryRevision.revision.desc())
                .offset((page - 1) * page_size).limit(page_size)
            )
        ).scalars().all()
        items = [
            FieldRevisionRead(
                revision=row.revision,
                geometry=geometry_to_geojson(row.geometry),
                area_sq_m=row.area_sq_m,
                created_at=row.created_at,
            )
            for row in rows
        ]
        return PaginatedResponse[FieldRevisionRead](**build_paginated_response(items, total, page, page_size))

    # Helpers

    async def _require_open_farm(self, db: AsyncSession, farmer, farm_id: uuid.UUID) -> None:
        farm = await get_owned_farm(db, farmer, farm_id, lock=True)
        if farm.archived_at is not None:
            raise _conflict("Farm is archived")

    async def _active_field_counts(self, db: AsyncSession, farm_ids: list[uuid.UUID]) -> dict[uuid.UUID, int]:
        if not farm_ids:
            return {}
        rows = await db.execute(
            select(FarmLocation.farm_id, func.count(FarmLocation.id))
            .where(FarmLocation.farm_id.in_(farm_ids), FarmLocation.archived_at.is_(None))
            .group_by(FarmLocation.farm_id)
        )
        return {farm_id: count for farm_id, count in rows.all()}

    async def _read_farm(self, db: AsyncSession, farm: Farm) -> FarmRead:
        counts = await self._active_field_counts(db, [farm.id])
        return self._farm_to_read(farm, counts.get(farm.id, 0))

    def _farm_to_read(self, farm: Farm, field_count: int) -> FarmRead:
        return FarmRead(
            id=farm.id,
            name=farm.name,
            locality=farm.locality,
            location=geometry_to_geojson(farm.location) if farm.location is not None else None,
            field_count=field_count,
            created_at=farm.created_at,
            updated_at=farm.updated_at,
            archived_at=farm.archived_at,
        )


field_service = FieldService()
