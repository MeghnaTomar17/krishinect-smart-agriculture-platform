"""Authentication service."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import UserRole
from app.core.security import create_access_token, hash_password, verify_password
from app.models.buyer import Buyer
from app.models.farmer import Farmer
from app.models.user import User
from app.schemas.auth import (
    BuyerRegisterRequest,
    FarmerRegisterRequest,
    LoginRequest,
    TokenResponse,
)


class AuthService:
    async def register_farmer(
        self,
        db: AsyncSession,
        payload: FarmerRegisterRequest,
    ) -> TokenResponse:
        await self._ensure_email_available(db, payload.email)
        user = User(
            email=payload.email.lower(),
            hashed_password=hash_password(payload.password),
            role=UserRole.FARMER,
        )
        db.add(user)
        await db.flush()

        farmer = Farmer(
            user_id=user.id,
            display_name=payload.display_name,
            phone=payload.phone,
            district=payload.district,
            state=payload.state,
        )
        db.add(farmer)
        await db.commit()
        await db.refresh(user)
        return self._build_token_response(user)

    async def register_buyer(
        self,
        db: AsyncSession,
        payload: BuyerRegisterRequest,
    ) -> TokenResponse:
        await self._ensure_email_available(db, payload.email)
        user = User(
            email=payload.email.lower(),
            hashed_password=hash_password(payload.password),
            role=UserRole.BUYER,
        )
        db.add(user)
        await db.flush()

        buyer = Buyer(
            user_id=user.id,
            display_name=payload.display_name,
            organization=payload.organization,
            phone=payload.phone,
        )
        db.add(buyer)
        await db.commit()
        await db.refresh(user)
        return self._build_token_response(user)

    async def login(self, db: AsyncSession, payload: LoginRequest) -> TokenResponse:
        result = await db.execute(select(User).where(User.email == payload.email.lower()))
        user = result.scalar_one_or_none()
        if user is None or not verify_password(payload.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is inactive",
            )
        return self._build_token_response(user)

    async def _ensure_email_available(self, db: AsyncSession, email: str) -> None:
        result = await db.execute(select(User).where(User.email == email.lower()))
        if result.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered",
            )

    def _build_token_response(self, user: User) -> TokenResponse:
        token = create_access_token(subject=str(user.id), role=user.role.value)
        return TokenResponse(access_token=token, role=user.role)


auth_service = AuthService()
