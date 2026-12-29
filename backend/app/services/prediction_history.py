"""Generic field-linked prediction recording. It never calls or alters a model."""

import logging
import uuid
from dataclasses import dataclass

from fastapi import HTTPException, Response
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.farmer import Farmer
from app.models.farm_location import FarmLocation
from app.models.field_history import FieldCropCycle
from app.models.prediction_record import PredictionRecord
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.prediction import PredictionRead
from app.services.field_access import get_farmer_for_user, get_owned_field
from app.utils.pagination import build_paginated_response

LOGGER = logging.getLogger(__name__)

RECORD_HEADER = "X-Prediction-Record-Id"
HISTORY_STATUS_HEADER = "X-Prediction-History-Status"


@dataclass(frozen=True)
class PredictionLink:
    field_id: uuid.UUID | None = None
    crop_cycle_id: uuid.UUID | None = None
    location: tuple[float, float] | None = None  # longitude, latitude; M03 only


@dataclass(frozen=True)
class PredictionKind:
    module_id: str
    prediction_type: str
    limitation: str


CROP_RECOMMENDATION = PredictionKind(
    "M01",
    "crop_recommendation",
    "Model estimate from the values entered. It is not field-validated; confirm with local agricultural advice.",
)
FERTILIZER_RECOMMENDATION = PredictionKind(
    "M02",
    "fertilizer_recommendation",
    "Model estimate from the values entered. It gives no dose; confirm with a soil test and local advice.",
)


DISEASE_DETECTION = PredictionKind("M03", "disease_detection", "Controlled-image classification, uncalibrated score; not a field diagnosis or treatment recommendation.")
YIELD_PREDICTION = PredictionKind("M04", "historical_regional_yield", "Historical district-level estimate, 2017–2022 only; field linkage is a reference, not individual-farm or current-season validation.")
MOISTURE_ESTIMATION = PredictionKind("M05", "next_day_soil_moisture", "Deterministic untrained persistence for one monitored 50 cm site; no irrigation quantity, threshold or farm-level generalization.")


async def check_observation_location(db: AsyncSession, field_id: uuid.UUID, location: tuple[float,float] | None) -> None:
    if location is None:
        return
    point = func.ST_SetSRID(func.ST_MakePoint(*location), 4326)
    kind, covered = (await db.execute(select(func.ST_GeometryType(FarmLocation.geometry), func.ST_Covers(FarmLocation.geometry, point)).where(FarmLocation.id == field_id))).one()
    if kind not in ("ST_Polygon", "ST_MultiPolygon"):
        raise HTTPException(422, "Select a polygon field or leave the observation unassigned")
    if not covered:
        raise HTTPException(422, "Observation must be inside the selected field boundary")


async def check_link(db: AsyncSession, user: User, link: PredictionLink) -> None:
    """Reject a foreign or archived field before the model is called."""

    if link.field_id is None:
        if link.crop_cycle_id is not None:
            raise HTTPException(status_code=422, detail="A crop cycle needs its field")
        return
    farmer = await get_farmer_for_user(db, user)
    await get_owned_field(db, farmer, link.field_id, writable=True)
    await check_observation_location(db, link.field_id, link.location)
    if link.crop_cycle_id is not None:
        cycle = await db.scalar(
            select(FieldCropCycle.id).where(
                FieldCropCycle.id == link.crop_cycle_id, FieldCropCycle.field_id == link.field_id
            )
        )
        if cycle is None:
            raise HTTPException(status_code=404, detail="Crop cycle not found")
    # Do not hold a transaction open while the remote model service is working.
    await db.commit()


async def record_prediction(
    db: AsyncSession,
    user: User,
    link: PredictionLink,
    kind: PredictionKind,
    request: BaseModel,
    result: BaseModel,
    response: Response,
) -> None:
    """Save a successful prediction. A storage failure never hides the result."""

    response.headers[HISTORY_STATUS_HEADER] = "not_saved"
    try:
        farmer = await get_farmer_for_user(db, user) if link.field_id is not None else None
        farmer_id = farmer.id if farmer is not None else await db.scalar(select(Farmer.id).where(Farmer.user_id == user.id))
        if farmer_id is None:
            return
        if link.field_id is not None:
            await get_owned_field(db, farmer, link.field_id, lock=True, writable=True)
            await check_observation_location(db, link.field_id, link.location)
            if link.crop_cycle_id is not None:
                cycle = await db.scalar(
                    select(FieldCropCycle.id).where(
                        FieldCropCycle.id == link.crop_cycle_id, FieldCropCycle.field_id == link.field_id
                    ).with_for_update()
                )
                if cycle is None:
                    raise HTTPException(status_code=404, detail="Crop cycle not found")
        output = result.model_dump(mode="json")
        record = PredictionRecord(
            farmer_id=farmer_id,
            field_id=link.field_id,
            crop_cycle_id=link.crop_cycle_id,
            module_id=kind.module_id,
            prediction_type=kind.prediction_type,
            model_version=output["model_version"],
            input_snapshot=request.model_dump(mode="json", by_alias=True),
            result=output,
            confidence=output.get("confidence"),
            limitation=kind.limitation,
        )
        db.add(record)
        await db.commit()
        response.headers[RECORD_HEADER] = str(record.id)
        response.headers[HISTORY_STATUS_HEADER] = "saved"
    except Exception as error:
        # The type only: inputs and results stay out of logs.
        LOGGER.error("Prediction history was not saved (type=%s)", type(error).__name__)
        try:
            await db.rollback()
        except Exception:
            LOGGER.error("Prediction history rollback failed")


async def list_predictions(
    db: AsyncSession,
    user: User,
    page: int,
    page_size: int,
    field_id: uuid.UUID | None,
    module_id: str | None,
) -> PaginatedResponse[PredictionRead]:
    farmer = await get_farmer_for_user(db, user)
    filters = [PredictionRecord.farmer_id == farmer.id]
    if field_id is not None:
        await get_owned_field(db, farmer, field_id)
        filters.append(PredictionRecord.field_id == field_id)
    if module_id is not None:
        filters.append(PredictionRecord.module_id == module_id)
    total = await db.scalar(select(func.count(PredictionRecord.id)).where(*filters)) or 0
    rows = (
        await db.execute(
            select(PredictionRecord).where(*filters)
            .order_by(PredictionRecord.created_at.desc(), PredictionRecord.id)
            .offset((page - 1) * page_size).limit(page_size)
        )
    ).scalars().all()
    items = [PredictionRead.model_validate(row) for row in rows]
    return PaginatedResponse[PredictionRead](**build_paginated_response(items, total, page, page_size))


async def get_prediction(db: AsyncSession, user: User, record_id: uuid.UUID) -> PredictionRead:
    farmer = await get_farmer_for_user(db, user)
    row = (
        await db.execute(
            select(PredictionRecord).where(
                PredictionRecord.id == record_id, PredictionRecord.farmer_id == farmer.id
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return PredictionRead.model_validate(row)
