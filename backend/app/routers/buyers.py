"""Buyer endpoints."""

from fastapi import APIRouter

from app.core.dependencies import DbSession, RequireBuyer
from app.schemas.buyer import BuyerProfileRead, BuyerProfileUpdate
from app.services.buyer_service import buyer_service

router = APIRouter()


@router.get("/profile", response_model=BuyerProfileRead)
async def get_buyer_profile(user: RequireBuyer, db: DbSession) -> BuyerProfileRead:
    return await buyer_service.get_profile(db, user)


@router.put("/profile", response_model=BuyerProfileRead)
async def update_buyer_profile(
    payload: BuyerProfileUpdate,
    user: RequireBuyer,
    db: DbSession,
) -> BuyerProfileRead:
    return await buyer_service.update_profile(db, user, payload)
