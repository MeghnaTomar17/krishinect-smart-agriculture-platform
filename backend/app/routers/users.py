"""User profile endpoints."""

from fastapi import APIRouter

from app.core.dependencies import CurrentUser
from app.schemas.user import UserRead

router = APIRouter()


@router.get("/me", response_model=UserRead)
async def get_current_user_profile(user: CurrentUser) -> UserRead:
    return UserRead.model_validate(user)
