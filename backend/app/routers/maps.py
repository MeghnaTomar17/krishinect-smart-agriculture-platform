"""GIS farm location endpoints."""

import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Query, status

from app.core.dependencies import DbSession, RequireFarmer
from app.schemas.map import FarmGeoJSONImport, FarmLocationCreate, FarmLocationPage, FarmLocationUpdate, GeoJSONFeatureCollection
from app.services.gis_service import gis_service
from app.services.observation_map import list_observations
from app.schemas.common import PaginatedResponse
from app.schemas.prediction import PredictionRead

router = APIRouter()


@router.get("/disease-observations", response_model=PaginatedResponse[PredictionRead])
async def disease_observations(user: RequireFarmer, db: DbSession, field_id: uuid.UUID | None = None,
                               page: int = Query(default=1, ge=1, le=10000),
                               page_size: int = Query(default=100, ge=1, le=100)):
    return await list_observations(db, user, field_id, page, page_size)


@router.get("/farms/page", response_model=FarmLocationPage)
async def list_farms_page(
    user: RequireFarmer,
    db: DbSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> FarmLocationPage:
    return await gis_service.list_farms_page(db, user, page, page_size)


@router.get("/farms/intersecting", response_model=GeoJSONFeatureCollection)
async def farms_intersecting(
    user: RequireFarmer,
    db: DbSession,
    west: float = Query(ge=-180, le=180),
    south: float = Query(ge=-90, le=90),
    east: float = Query(ge=-180, le=180),
    north: float = Query(ge=-90, le=90),
    limit: int = Query(default=50, ge=1, le=100),
) -> GeoJSONFeatureCollection:
    if west >= east or south >= north:
        raise HTTPException(status_code=422, detail="Bounding box bounds are invalid")
    return await gis_service.farms_intersecting(db, user, west, south, east, north, limit)


@router.get("/farms/nearby", response_model=GeoJSONFeatureCollection)
async def farms_nearby(
    user: RequireFarmer,
    db: DbSession,
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
    radius_m: float = Query(default=5_000, gt=0, le=50_000),
    limit: int = Query(default=50, ge=1, le=100),
) -> GeoJSONFeatureCollection:
    return await gis_service.farms_nearby(db, user, latitude, longitude, radius_m, limit)


@router.post("/farms/import", response_model=GeoJSONFeatureCollection, status_code=status.HTTP_201_CREATED)
async def import_farms(payload: FarmGeoJSONImport, user: RequireFarmer, db: DbSession) -> GeoJSONFeatureCollection:
    return await gis_service.import_farms(db, user, payload.features)


@router.get("/farms", response_model=GeoJSONFeatureCollection)
async def list_farms(user: RequireFarmer, db: DbSession) -> GeoJSONFeatureCollection:
    return await gis_service.list_farms(db, user)


@router.get("/farms/{farm_id}")
async def get_farm(farm_id: uuid.UUID, user: RequireFarmer, db: DbSession) -> dict[str, Any]:
    return await gis_service.get_farm(db, user, farm_id)


@router.post("/farms", status_code=status.HTTP_201_CREATED)
async def create_farm(
    payload: FarmLocationCreate,
    user: RequireFarmer,
    db: DbSession,
) -> dict[str, Any]:
    return await gis_service.create_farm(db, user, payload)


@router.put("/farms/{farm_id}")
async def update_farm(
    farm_id: uuid.UUID,
    payload: FarmLocationUpdate,
    user: RequireFarmer,
    db: DbSession,
) -> dict[str, Any]:
    return await gis_service.update_farm(db, user, farm_id, payload)


@router.delete("/farms/{farm_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_farm(
    farm_id: uuid.UUID,
    user: RequireFarmer,
    db: DbSession,
) -> None:
    await gis_service.delete_farm(db, user, farm_id)
