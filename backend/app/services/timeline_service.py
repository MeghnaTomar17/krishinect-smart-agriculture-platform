"""Field timeline derived from the source tables, with a stable keyset cursor."""

import base64
import uuid
from datetime import datetime

from fastapi import HTTPException
from sqlalchemy import DateTime, String, cast, func, literal, select, tuple_, union_all
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.farm_location import FarmLocation
from app.models.field_geometry_revision import FieldGeometryRevision
from app.models.field_history import FieldActivity, FieldCropCycle, FieldSoilObservation
from app.models.prediction_record import PredictionRecord
from app.models.user import User
from app.schemas.field_history import (
    ActivityRead,
    CropCycleRead,
    SoilObservationRead,
    TimelineItem,
    TimelinePage,
)
from app.schemas.prediction import PredictionRead
from app.services.field_access import get_farmer_for_user, get_owned_field

DATE_KINDS = frozenset({"sowing", "harvest", "soil_observation"})


def _encode_cursor(occurred_at: datetime, kind: str, item_id: uuid.UUID) -> str:
    raw = f"{occurred_at.isoformat()}|{kind}|{item_id}"
    return base64.urlsafe_b64encode(raw.encode()).decode()


def _decode_cursor(cursor: str) -> tuple[datetime, str, uuid.UUID]:
    try:
        occurred_at, kind, item_id = base64.urlsafe_b64decode(cursor.encode()).decode().split("|")
        parsed = datetime.fromisoformat(occurred_at)
        if parsed.tzinfo is None:
            raise ValueError("cursor timestamp needs a zone")
        return parsed, kind, uuid.UUID(item_id)
    except (ValueError, UnicodeError) as error:
        raise HTTPException(status_code=422, detail="Invalid timeline cursor") from error


def _source(kind: str, id_column, occurred_at, *conditions):
    return select(
        id_column.label("id"),
        cast(literal(kind), String).label("kind"),
        occurred_at.label("occurred_at"),
    ).where(*conditions)


def _as_utc_midnight(column):
    return func.timezone("UTC", cast(column, DateTime()), type_=DateTime(timezone=True))


def _event_sources(field_id: uuid.UUID) -> list:
    return [
        _source("field_created", FarmLocation.id, FarmLocation.created_at, FarmLocation.id == field_id),
        _source(
            "geometry_revised",
            FieldGeometryRevision.id,
            FieldGeometryRevision.created_at,
            FieldGeometryRevision.field_id == field_id,
            FieldGeometryRevision.revision > 1,
        ),
        _source(
            "sowing",
            FieldCropCycle.id,
            _as_utc_midnight(FieldCropCycle.sowing_date),
            FieldCropCycle.field_id == field_id,
            FieldCropCycle.sowing_date.is_not(None),
        ),
        _source(
            "harvest",
            FieldCropCycle.id,
            _as_utc_midnight(FieldCropCycle.actual_harvest_date),
            FieldCropCycle.field_id == field_id,
            FieldCropCycle.actual_harvest_date.is_not(None),
        ),
        _source(
            "soil_observation",
            FieldSoilObservation.id,
            _as_utc_midnight(FieldSoilObservation.observed_on),
            FieldSoilObservation.field_id == field_id,
        ),
        _source("activity", FieldActivity.id, FieldActivity.occurred_at, FieldActivity.field_id == field_id),
        _source("prediction", PredictionRecord.id, PredictionRecord.created_at, PredictionRecord.field_id == field_id),
    ]


class TimelineService:
    async def get(
        self, db: AsyncSession, user: User, field_id: uuid.UUID, cursor: str | None, limit: int
    ) -> TimelinePage:
        farmer = await get_farmer_for_user(db, user)
        await get_owned_field(db, farmer, field_id)
        events = union_all(*_event_sources(field_id)).subquery()
        keys = tuple_(events.c.occurred_at, events.c.kind, events.c.id)
        query = select(events.c.id, events.c.kind, events.c.occurred_at)
        if cursor:
            query = query.where(keys < tuple_(*_decode_cursor(cursor)))
        query = query.order_by(events.c.occurred_at.desc(), events.c.kind.desc(), events.c.id.desc())
        rows = (await db.execute(query.limit(limit + 1))).all()
        page = rows[:limit]
        details = await self._details(db, page)
        items = []
        for row in page:
            data, voided = details[(row.kind, row.id)]
            items.append(
                TimelineItem(
                    id=row.id,
                    kind=row.kind,
                    occurred_at=row.occurred_at,
                    precision="date" if row.kind in DATE_KINDS else "time",
                    voided=voided,
                    data=data,
                )
            )
        next_cursor = None
        if len(rows) > limit:
            last = page[-1]
            next_cursor = _encode_cursor(last.occurred_at, last.kind, last.id)
        return TimelinePage(items=items, next_cursor=next_cursor)

    async def _details(self, db: AsyncSession, rows) -> dict:
        ids: dict[str, list[uuid.UUID]] = {}
        for row in rows:
            ids.setdefault(row.kind, []).append(row.id)

        async def load(model, wanted):
            if not wanted:
                return []
            return (await db.execute(select(model).where(model.id.in_(wanted)))).scalars().all()

        details: dict = {}
        for field in await load(FarmLocation, ids.get("field_created")):
            details[("field_created", field.id)] = ({"name": field.name}, False)
        for revision in await load(FieldGeometryRevision, ids.get("geometry_revised")):
            data = {"revision": revision.revision, "area_sq_m": revision.area_sq_m}
            details[("geometry_revised", revision.id)] = (data, False)
        cycle_ids = ids.get("sowing", []) + ids.get("harvest", [])
        for cycle in await load(FieldCropCycle, cycle_ids):
            data = CropCycleRead.model_validate(cycle).model_dump(mode="json")
            details[("sowing", cycle.id)] = details[("harvest", cycle.id)] = (data, False)
        for observation in await load(FieldSoilObservation, ids.get("soil_observation")):
            data = SoilObservationRead.model_validate(observation).model_dump(mode="json")
            details[("soil_observation", observation.id)] = (data, observation.voided_at is not None)
        for activity in await load(FieldActivity, ids.get("activity")):
            data = ActivityRead.model_validate(activity).model_dump(mode="json")
            details[("activity", activity.id)] = (data, activity.voided_at is not None)
        for record in await load(PredictionRecord, ids.get("prediction")):
            data = PredictionRead.model_validate(record).model_dump(mode="json")
            details[("prediction", record.id)] = (data, False)
        return details


timeline_service = TimelineService()
