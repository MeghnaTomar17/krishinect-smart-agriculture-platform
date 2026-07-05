"""Buyer profile service."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.buyer import Buyer
from app.models.user import User
from app.schemas.buyer import BuyerProfileRead, BuyerProfileUpdate


class BuyerService:
    async def get_profile(self, db: AsyncSession, user: User) -> BuyerProfileRead:
        buyer = await self._get_buyer_for_user(db, user)
        return BuyerProfileRead.model_validate(buyer)

    async def update_profile(
        self,
        db: AsyncSession,
        user: User,
        payload: BuyerProfileUpdate,
    ) -> BuyerProfileRead:
        buyer = await self._get_buyer_for_user(db, user)
        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(buyer, field, value)
        await db.commit()
        await db.refresh(buyer)
        return BuyerProfileRead.model_validate(buyer)

    async def _get_buyer_for_user(self, db: AsyncSession, user: User) -> Buyer:
        result = await db.execute(select(Buyer).where(Buyer.user_id == user.id))
        buyer = result.scalar_one_or_none()
        if buyer is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Buyer profile not found",
            )
        return buyer


buyer_service = BuyerService()
