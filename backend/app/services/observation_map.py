"""Bounded owner-scoped M03 observation browsing, independent of inference."""

import uuid

from sqlalchemy import Numeric, case, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.prediction_record import PredictionRecord
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.prediction import PredictionRead
from app.services.field_access import get_farmer_for_user, get_owned_field
from app.utils.pagination import build_paginated_response


def valid_coordinate(name: str, bound: int):
    value = PredictionRecord.input_snapshot[name]
    # CASE prevents casting malformed historical string/object values; no fabricated
    # coordinate is returned for absent geotags (including JSON nulls).
    numeric = case((func.jsonb_typeof(value) == "number", cast(value.astext, Numeric)), else_=None)
    return numeric.between(-bound, bound)


async def list_observations(db: AsyncSession, user: User, field_id: uuid.UUID | None, page: int, page_size: int) -> PaginatedResponse[PredictionRead]:
    farmer = await get_farmer_for_user(db, user)
    filters = [PredictionRecord.farmer_id == farmer.id, PredictionRecord.module_id == "M03",
               valid_coordinate("latitude", 90), valid_coordinate("longitude", 180)]
    if field_id is not None:
        await get_owned_field(db, farmer, field_id)
        filters.append(PredictionRecord.field_id == field_id)
    total = await db.scalar(select(func.count(PredictionRecord.id)).where(*filters)) or 0
    rows = (await db.execute(select(PredictionRecord).where(*filters)
                             .order_by(PredictionRecord.created_at.desc(), PredictionRecord.id)
                             .offset((page - 1) * page_size).limit(page_size))).scalars().all()
    return PaginatedResponse[PredictionRead](**build_paginated_response([PredictionRead.model_validate(row) for row in rows], total, page, page_size))
