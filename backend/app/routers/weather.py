"""Current and forecast weather endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import DbSession, RequireFarmer
from app.models.farm_location import FarmLocation
from app.models.farmer import Farmer
from app.schemas.weather import WeatherRead
from app.services.weather_provider import WeatherProvider, configured_weather_provider
from app.services.weather_service import WeatherService

router = APIRouter()


def get_weather_provider() -> WeatherProvider:
    return configured_weather_provider()


WeatherProviderDep = Annotated[WeatherProvider, Depends(get_weather_provider)]


@router.get("/current", response_model=WeatherRead)
async def current_weather(
    latitude: float = Query(ge=-90, le=90), longitude: float = Query(ge=-180, le=180),
    days: int = Query(default=1, ge=1, le=7), provider: WeatherProviderDep = None,
) -> WeatherRead:
    return await WeatherService(provider).get(latitude, longitude, days)


@router.get("/forecast", response_model=WeatherRead)
async def weather_forecast(
    latitude: float = Query(ge=-90, le=90), longitude: float = Query(ge=-180, le=180),
    days: int = Query(default=7, ge=1, le=7), provider: WeatherProviderDep = None,
) -> WeatherRead:
    return await WeatherService(provider).get(latitude, longitude, days)


@router.get("/farms/{farm_id}", response_model=WeatherRead)
async def farm_weather(
    farm_id: uuid.UUID, user: RequireFarmer, db: DbSession, provider: WeatherProviderDep,
    days: int = Query(default=7, ge=1, le=7),
) -> WeatherRead:
    location = await db.execute(
        select(func.ST_X(func.ST_Centroid(FarmLocation.geometry)), func.ST_Y(func.ST_Centroid(FarmLocation.geometry)))
        .join(Farmer, FarmLocation.farmer_id == Farmer.id)
        .where(FarmLocation.id == farm_id, Farmer.user_id == user.id, FarmLocation.archived_at.is_(None))
    )
    coords = location.one_or_none()
    if coords is None:
        raise HTTPException(status_code=404, detail="Farm not found")
    longitude, latitude = coords
    return await WeatherService(provider).get(latitude, longitude, days)
