"""Farmer profile and dashboard stats service."""

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ListingStatus
from app.models.crop_listing import CropListing
from app.models.farmer import Farmer
from app.models.user import User
from app.schemas.farmer import FarmerProfileRead, FarmerProfileUpdate, FarmerStatsRead


class FarmerService:
    async def get_profile(self, db: AsyncSession, user: User) -> FarmerProfileRead:
        farmer = await self._get_farmer_for_user(db, user)
        return FarmerProfileRead.model_validate(farmer)

    async def update_profile(
        self,
        db: AsyncSession,
        user: User,
        payload: FarmerProfileUpdate,
    ) -> FarmerProfileRead:
        farmer = await self._get_farmer_for_user(db, user)
        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(farmer, field, value)
        await db.commit()
        await db.refresh(farmer)
        return FarmerProfileRead.model_validate(farmer)

    async def get_stats(self, db: AsyncSession, user: User) -> FarmerStatsRead:
        farmer = await self._get_farmer_for_user(db, user)
        total_result = await db.execute(
            select(func.count()).select_from(CropListing).where(CropListing.farmer_id == farmer.id)
        )
        active_result = await db.execute(
            select(func.count())
            .select_from(CropListing)
            .where(
                CropListing.farmer_id == farmer.id,
                CropListing.status == ListingStatus.ACTIVE,
            )
        )
        return FarmerStatsRead(
            listings_count=int(total_result.scalar_one()),
            active_listings_count=int(active_result.scalar_one()),
        )

    async def _get_farmer_for_user(self, db: AsyncSession, user: User) -> Farmer:
        result = await db.execute(select(Farmer).where(Farmer.user_id == user.id))
        farmer = result.scalar_one_or_none()
        if farmer is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Farmer profile not found",
            )
        return farmer


farmer_service = FarmerService()
