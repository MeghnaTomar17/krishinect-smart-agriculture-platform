"""Authenticated, role-scoped analytics APIs."""

from datetime import date, timedelta

from fastapi import APIRouter, HTTPException, Query

from app.core.dependencies import DbSession, RequireBuyer, RequireFarmer
from app.schemas.analytics import BuyerAnalyticsRead, FarmerAnalyticsRead
from app.services.analytics_service import analytics_service

router = APIRouter()


@router.get("/farmer", response_model=FarmerAnalyticsRead)
async def farmer_analytics(
    user: RequireFarmer,
    db: DbSession,
    from_date: date = Query(default_factory=lambda: date.today() - timedelta(days=29)),
    to_date: date = Query(default_factory=date.today),
) -> FarmerAnalyticsRead:
    if from_date > to_date:
        raise HTTPException(status_code=422, detail="Request validation failed")
    if (to_date - from_date).days > 364:
        raise HTTPException(status_code=422, detail="Request validation failed")
    return await analytics_service.farmer_summary(db, user, from_date, to_date)


@router.get("/buyer", response_model=BuyerAnalyticsRead)
async def buyer_analytics(user: RequireBuyer, db: DbSession) -> BuyerAnalyticsRead:
    return await analytics_service.buyer_summary(db, user)
