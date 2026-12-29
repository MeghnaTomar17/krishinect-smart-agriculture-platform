"""Owner-scoped crop cycle, soil observation and activity operations."""

import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.crop_category import CropCategory
from app.models.field_history import FieldActivity, FieldCropCycle, FieldSoilMeasurement, FieldSoilObservation
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.field_history import (
    ActivityCreate,
    ActivityRead,
    CropCycleCreate,
    CropCycleRead,
    CropCycleUpdate,
    SoilObservationCreate,
    SoilObservationRead,
    VoidRecord,
)
from app.services.field_access import get_farmer_for_user, get_owned_field
from app.utils.pagination import build_paginated_response

ALLOWED_STATUS_CHANGES = {
    "planned": {"active", "closed"},
    "active": {"harvested", "closed"},
    "harvested": {"closed"},
    "closed": set(),
}


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


def _not_found(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


class FieldHistoryService:
    async def _field(self, db: AsyncSession, user: User, field_id: uuid.UUID, *, writing: bool = False):
        farmer = await get_farmer_for_user(db, user)
        return await get_owned_field(db, farmer, field_id, lock=writing, writable=writing)

    async def _page(self, db, model, read_model, field_id, order_by, page, page_size):
        condition = model.field_id == field_id
        total = await db.scalar(select(func.count(model.id)).where(condition)) or 0
        rows = (
            await db.execute(
                select(model).where(condition).order_by(*order_by)
                .offset((page - 1) * page_size).limit(page_size)
            )
        ).scalars().all()
        items = [read_model.model_validate(row) for row in rows]
        return PaginatedResponse[read_model](**build_paginated_response(items, total, page, page_size))

    async def _child(self, db, model, field_id, child_id, detail, *, lock=False):
        query = select(model).where(model.id == child_id, model.field_id == field_id)
        if lock:
            query = query.with_for_update().execution_options(populate_existing=True)
        row = (await db.execute(query)).scalar_one_or_none()
        if row is None:
            raise _not_found(detail)
        return row

    async def _check_cycle(self, db, field_id, cycle_id: uuid.UUID | None) -> None:
        if cycle_id is not None:
            await self._child(db, FieldCropCycle, field_id, cycle_id, "Crop cycle not found")

    # Crop cycles

    async def list_cycles(self, db: AsyncSession, user: User, field_id: uuid.UUID, page: int, page_size: int):
        await self._field(db, user, field_id)
        order = (FieldCropCycle.created_at.desc(), FieldCropCycle.id)
        return await self._page(db, FieldCropCycle, CropCycleRead, field_id, order, page, page_size)

    async def get_cycle(self, db: AsyncSession, user: User, field_id: uuid.UUID, cycle_id: uuid.UUID):
        await self._field(db, user, field_id)
        cycle = await self._child(db, FieldCropCycle, field_id, cycle_id, "Crop cycle not found")
        return CropCycleRead.model_validate(cycle)

    async def create_cycle(self, db: AsyncSession, user: User, field_id: uuid.UUID, payload: CropCycleCreate):
        await self._field(db, user, field_id, writing=True)
        cycle = FieldCropCycle(field_id=field_id, **payload.model_dump())
        await self._validate_cycle(db, cycle)
        db.add(cycle)
        await db.commit()
        await db.refresh(cycle)
        return CropCycleRead.model_validate(cycle)

    async def update_cycle(
        self, db: AsyncSession, user: User, field_id: uuid.UUID, cycle_id: uuid.UUID, payload: CropCycleUpdate
    ):
        await self._field(db, user, field_id, writing=True)
        cycle = await self._child(db, FieldCropCycle, field_id, cycle_id, "Crop cycle not found", lock=True)
        if cycle.status == "closed":
            raise _conflict("Crop cycle is closed")
        changes = payload.model_dump(exclude_unset=True)
        new_status = changes.get("status", cycle.status)
        if new_status != cycle.status and new_status not in ALLOWED_STATUS_CHANGES[cycle.status]:
            raise _conflict("Invalid crop cycle status change")
        for name, value in changes.items():
            setattr(cycle, name, value)
        await self._validate_cycle(db, cycle)
        await db.commit()
        await db.refresh(cycle)
        return CropCycleRead.model_validate(cycle)

    async def _validate_cycle(self, db: AsyncSession, cycle: FieldCropCycle) -> None:
        """Check the merged state. Raising leaves the transaction uncommitted."""

        problem = None
        harvest_recorded = cycle.actual_harvest_date is not None or cycle.harvest_quantity is not None
        if cycle.status == "harvested" and cycle.actual_harvest_date is None:
            problem = "Harvest date is required"
        elif cycle.status in ("planned", "active") and harvest_recorded:
            problem = "Harvest details require a harvested crop cycle"
        elif (cycle.harvest_quantity is None) != (cycle.harvest_unit is None):
            problem = "Harvest quantity and unit go together"
        elif cycle.sowing_date is not None and any(
            later is not None and later < cycle.sowing_date
            for later in (cycle.expected_harvest_date, cycle.actual_harvest_date)
        ):
            problem = "Harvest date cannot be before sowing date"
        if problem is None and cycle.crop_category_id is not None:
            with db.no_autoflush:
                category = await db.get(CropCategory, cycle.crop_category_id)
                if category is None or category.mandi_only:
                    problem = "Invalid category"
        if problem:
            await db.rollback()
            raise HTTPException(status_code=422, detail=problem)

    # Soil observations

    async def list_soil(self, db: AsyncSession, user: User, field_id: uuid.UUID, page: int, page_size: int):
        await self._field(db, user, field_id)
        order = (FieldSoilObservation.observed_on.desc(), FieldSoilObservation.id)
        return await self._page(db, FieldSoilObservation, SoilObservationRead, field_id, order, page, page_size)

    async def create_soil(
        self, db: AsyncSession, user: User, field_id: uuid.UUID, payload: SoilObservationCreate
    ):
        await self._field(db, user, field_id, writing=True)
        await self._check_cycle(db, field_id, payload.crop_cycle_id)
        observation = FieldSoilObservation(
            field_id=field_id,
            created_by_user_id=user.id,
            measurements=[FieldSoilMeasurement(**item.model_dump()) for item in payload.measurements],
            **payload.model_dump(exclude={"measurements"}),
        )
        db.add(observation)
        await db.commit()
        return await self._read_soil(db, field_id, observation.id)

    async def void_soil(
        self, db: AsyncSession, user: User, field_id: uuid.UUID, record_id: uuid.UUID, payload: VoidRecord
    ):
        await self._void(db, user, FieldSoilObservation, field_id, record_id, payload)
        return await self._read_soil(db, field_id, record_id)

    async def _read_soil(self, db, field_id, record_id) -> SoilObservationRead:
        row = (
            await db.execute(
                select(FieldSoilObservation)
                .where(FieldSoilObservation.id == record_id, FieldSoilObservation.field_id == field_id)
                .execution_options(populate_existing=True)
            )
        ).scalar_one()
        return SoilObservationRead.model_validate(row)

    # Activities

    async def list_activities(self, db: AsyncSession, user: User, field_id: uuid.UUID, page: int, page_size: int):
        await self._field(db, user, field_id)
        order = (FieldActivity.occurred_at.desc(), FieldActivity.id)
        return await self._page(db, FieldActivity, ActivityRead, field_id, order, page, page_size)

    async def create_activity(self, db: AsyncSession, user: User, field_id: uuid.UUID, payload: ActivityCreate):
        await self._field(db, user, field_id, writing=True)
        await self._check_cycle(db, field_id, payload.crop_cycle_id)
        activity = FieldActivity(field_id=field_id, created_by_user_id=user.id, **payload.model_dump())
        db.add(activity)
        await db.commit()
        await db.refresh(activity)
        return ActivityRead.model_validate(activity)

    async def void_activity(
        self, db: AsyncSession, user: User, field_id: uuid.UUID, record_id: uuid.UUID, payload: VoidRecord
    ):
        activity = await self._void(db, user, FieldActivity, field_id, record_id, payload)
        await db.refresh(activity)
        return ActivityRead.model_validate(activity)

    async def _void(self, db, user, model, field_id, record_id, payload: VoidRecord):
        await self._field(db, user, field_id, writing=True)
        record = await self._child(db, model, field_id, record_id, "Record not found", lock=True)
        if record.voided_at is not None:
            raise _conflict("Record is already voided")
        record.voided_at = datetime.now(timezone.utc)
        record.void_reason = payload.reason
        await db.commit()
        return record


field_history_service = FieldHistoryService()
