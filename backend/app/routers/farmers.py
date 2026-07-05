"""Farmer endpoints."""

from fastapi import APIRouter

from app.core.dependencies import DbSession, RequireFarmer
from app.schemas.farmer import FarmerProfileRead, FarmerProfileUpdate, FarmerStatsRead
from app.services.farmer_service import farmer_service

router = APIRouter()


@router.get("/profile", response_model=FarmerProfileRead)
async def get_farmer_profile(user: RequireFarmer, db: DbSession) -> FarmerProfileRead:
    return await farmer_service.get_profile(db, user)


@router.put("/profile", response_model=FarmerProfileRead)
async def update_farmer_profile(
    payload: FarmerProfileUpdate,
    user: RequireFarmer,
    db: DbSession,
) -> FarmerProfileRead:
    return await farmer_service.update_profile(db, user, payload)


@router.get("/stats", response_model=FarmerStatsRead)
async def get_farmer_stats(user: RequireFarmer, db: DbSession) -> FarmerStatsRead:
    return await farmer_service.get_stats(db, user)
