"""Authentication endpoints."""

from fastapi import APIRouter, status

from app.core.dependencies import DbSession
from app.schemas.auth import (
    BuyerRegisterRequest,
    FarmerRegisterRequest,
    LoginRequest,
    TokenResponse,
)
from app.services.auth_service import auth_service

router = APIRouter()


@router.post("/register/farmer", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register_farmer(payload: FarmerRegisterRequest, db: DbSession) -> TokenResponse:
    return await auth_service.register_farmer(db, payload)


@router.post("/register/buyer", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register_buyer(payload: BuyerRegisterRequest, db: DbSession) -> TokenResponse:
    return await auth_service.register_buyer(db, payload)


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: DbSession) -> TokenResponse:
    return await auth_service.login(db, payload)
