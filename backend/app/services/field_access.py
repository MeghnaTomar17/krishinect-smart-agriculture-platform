"""Owner-scoped lookups and the single write path for field boundaries."""

import uuid
from typing import Any

from fastapi import HTTPException, status
from geoalchemy2 import Geography
from sqlalchemy import cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.farm import Farm
from app.models.farm_location import FarmLocation
from app.models.farmer import Farmer
from app.models.field_geometry_revision import FieldGeometryRevision
from app.models.user import User
from app.utils.geo_utils import geojson_geometry_to_element

MIN_BOUNDARY_AREA_SQ_M = 1.0


async def get_farmer_for_user(db: AsyncSession, user: User) -> Farmer:
    farmer = (await db.execute(select(Farmer).where(Farmer.user_id == user.id))).scalar_one_or_none()
    if farmer is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Farmer profile required")
    return farmer


async def get_owned_farm(db: AsyncSession, farmer: Farmer, farm_id: uuid.UUID, *, lock: bool = False) -> Farm:
    query = select(Farm).where(Farm.id == farm_id, Farm.farmer_id == farmer.id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    farm = (await db.execute(query)).scalar_one_or_none()
    if farm is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farm not found")
    return farm


async def get_owned_field(
    db: AsyncSession,
    farmer: Farmer,
    field_id: uuid.UUID,
    *,
    lock: bool = False,
    writable: bool = False,
) -> FarmLocation:
    """Return the caller's field. A missing and a foreign id are indistinguishable."""

    query = select(FarmLocation).where(FarmLocation.id == field_id, FarmLocation.farmer_id == farmer.id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    field = (await db.execute(query)).scalar_one_or_none()
    if field is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Field not found")
    if writable and field.archived_at is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Field is archived")
    return field


async def save_boundary(db: AsyncSession, field: FarmLocation, geometry: dict[str, Any], user: User) -> None:
    """Assign a validated boundary, derive its area and record the current revision.

    The caller sets ``field.revision`` and commits. A point keeps whatever manual
    ``area_hectares`` the caller assigned.
    """

    field.geometry = geojson_geometry_to_element(geometry)
    if geometry["type"] == "Point":
        field.area_sq_m = None
        db.add(field)
        await db.flush()
    else:
        field.area_sq_m = None
        db.add(field)
        await db.flush()
        area = await db.scalar(
            select(func.ST_Area(cast(FarmLocation.geometry, Geography(srid=4326)))).where(FarmLocation.id == field.id)
        )
        if area is None or area < MIN_BOUNDARY_AREA_SQ_M:
            await db.rollback()
            raise HTTPException(status_code=422, detail="Field boundary is too small")
        field.area_sq_m = float(area)
        field.area_hectares = float(area) / 10_000
    db.add(
        FieldGeometryRevision(
            field_id=field.id,
            revision=field.revision,
            geometry=geojson_geometry_to_element(geometry),
            area_sq_m=field.area_sq_m,
            created_by_user_id=user.id,
        )
    )
    await db.flush()
