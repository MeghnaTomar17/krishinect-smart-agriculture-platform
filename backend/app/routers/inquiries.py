"""Purchase inquiry and favorite endpoints."""

import uuid

from fastapi import APIRouter, Header, Query, Response, status

from app.core.dependencies import CurrentUser, DbSession, RequireBuyer, RequireFarmer
from app.schemas.common import PaginatedResponse
from app.schemas.crop import CropListingRead
from app.schemas.inquiry import InquiryCreate, InquiryRead, InquiryRespond, InquiryStatus
from app.services.auth_rate_limiter import enforce_rate_limit
from app.services.inquiry_service import inquiry_service

router = APIRouter()
favorites_router = APIRouter()


@router.post("", response_model=InquiryRead, status_code=status.HTTP_201_CREATED)
async def create_inquiry(
    payload: InquiryCreate,
    user: RequireBuyer,
    db: DbSession,
    response: Response,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8, max_length=64),
):
    await enforce_rate_limit(db, scope="inquiry", identity=str(user.id), limit=30, window_seconds=3600)
    inquiry, created = await inquiry_service.create(db, user, idempotency_key, payload)
    if not created:
        response.status_code = status.HTTP_200_OK
    return inquiry


@router.get("", response_model=PaginatedResponse[InquiryRead])
async def list_inquiries(
    user: CurrentUser,
    db: DbSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: InquiryStatus | None = Query(default=None, alias="status"),
):
    return await inquiry_service.list(db, user, page, page_size, status_filter)


@router.get("/{inquiry_id}", response_model=InquiryRead)
async def get_inquiry(inquiry_id: uuid.UUID, user: CurrentUser, db: DbSession):
    return await inquiry_service.get(db, user, inquiry_id)


@router.post("/{inquiry_id}/respond", response_model=InquiryRead)
async def respond(inquiry_id: uuid.UUID, payload: InquiryRespond, user: RequireFarmer, db: DbSession):
    return await inquiry_service.respond(db, user, inquiry_id, payload)


@router.post("/{inquiry_id}/withdraw", response_model=InquiryRead)
async def withdraw(inquiry_id: uuid.UUID, user: RequireBuyer, db: DbSession):
    return await inquiry_service.withdraw(db, user, inquiry_id)


@router.post("/{inquiry_id}/close", response_model=InquiryRead)
async def close(inquiry_id: uuid.UUID, user: CurrentUser, db: DbSession):
    return await inquiry_service.close(db, user, inquiry_id)


@favorites_router.get("", response_model=PaginatedResponse[CropListingRead])
async def list_favorites(
    user: RequireBuyer,
    db: DbSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    return await inquiry_service.list_favorites(db, user, page, page_size)


@favorites_router.put("/{listing_id}", status_code=status.HTTP_204_NO_CONTENT)
async def add_favorite(listing_id: uuid.UUID, user: RequireBuyer, db: DbSession) -> None:
    await inquiry_service.add_favorite(db, user, listing_id)


@favorites_router.delete("/{listing_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_favorite(listing_id: uuid.UUID, user: RequireBuyer, db: DbSession) -> None:
    await inquiry_service.remove_favorite(db, user, listing_id)
