"""Marketplace crop listing endpoints."""

import uuid
from decimal import Decimal

from fastapi import APIRouter, Query, UploadFile, status

from app.core.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, ListingStatus
from app.core.dependencies import DbSession, OptionalCurrentUser, RequireFarmer
from app.schemas.common import PaginatedResponse
from app.schemas.crop import (
    CropCategoryRead,
    CropListingCreate,
    CropListingRead,
    CropListingStatusUpdate,
    CropListingUpdate,
    ImageUploadResponse,
    ListingAnalyticsRead,
    ListingSortField,
    SortOrder,
)
from app.services.crop_service import crop_service
from app.utils.uploads import save_listing_image

router = APIRouter()


@router.get("/categories", response_model=list[CropCategoryRead])
async def list_categories(db: DbSession) -> list[CropCategoryRead]:
    return await crop_service.list_categories(db)


@router.get("/listings", response_model=PaginatedResponse[CropListingRead])
async def browse_listings(
    db: DbSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    search: str | None = Query(default=None, max_length=255),
    category_id: uuid.UUID | None = None,
    state: str | None = Query(default=None, max_length=128),
    district: str | None = Query(default=None, max_length=128),
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    min_quantity: Decimal | None = Query(default=None, ge=0),
    max_quantity: Decimal | None = Query(default=None, ge=0),
    unit: str | None = Query(default=None, max_length=32),
    sort_by: ListingSortField = ListingSortField.CREATED_AT,
    sort_order: SortOrder = SortOrder.DESC,
    latitude: float | None = Query(default=None, ge=-90, le=90),
    longitude: float | None = Query(default=None, ge=-180, le=180),
    radius_km: float | None = Query(default=None, gt=0, le=200),
) -> PaginatedResponse[CropListingRead]:
    return await crop_service.browse_listings(
        db,
        page=page,
        page_size=page_size,
        search=search,
        category_id=category_id,
        state=state,
        district=district,
        min_price=min_price,
        max_price=max_price,
        min_quantity=min_quantity,
        max_quantity=max_quantity,
        unit=unit,
        sort_by=sort_by,
        sort_order=sort_order,
        latitude=latitude,
        longitude=longitude,
        radius_km=radius_km,
    )


@router.get("/listings/mine", response_model=PaginatedResponse[CropListingRead])
async def list_my_listings(
    user: RequireFarmer,
    db: DbSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    status_filter: ListingStatus | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=255),
    unit: str | None = Query(default=None, max_length=32),
    sort_by: ListingSortField = ListingSortField.CREATED_AT,
    sort_order: SortOrder = SortOrder.DESC,
) -> PaginatedResponse[CropListingRead]:
    return await crop_service.list_my_listings(
        db,
        user,
        page=page,
        page_size=page_size,
        status_filter=status_filter,
        search=search,
        unit=unit,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/listings/analytics", response_model=ListingAnalyticsRead)
async def listing_analytics(user: RequireFarmer, db: DbSession) -> ListingAnalyticsRead:
    return await crop_service.get_analytics(db, user)


@router.get("/listings/{listing_id}", response_model=CropListingRead)
async def get_listing(
    listing_id: uuid.UUID,
    db: DbSession,
    user: OptionalCurrentUser,
) -> CropListingRead:
    return await crop_service.get_listing(db, listing_id, user)


@router.post("/listings", response_model=CropListingRead, status_code=status.HTTP_201_CREATED)
async def create_listing(
    payload: CropListingCreate,
    user: RequireFarmer,
    db: DbSession,
) -> CropListingRead:
    return await crop_service.create_listing(db, user, payload)


@router.put("/listings/{listing_id}", response_model=CropListingRead)
async def update_listing(
    listing_id: uuid.UUID,
    payload: CropListingUpdate,
    user: RequireFarmer,
    db: DbSession,
) -> CropListingRead:
    return await crop_service.update_listing(db, user, listing_id, payload)


@router.patch("/listings/{listing_id}/status", response_model=CropListingRead)
async def update_listing_status(
    listing_id: uuid.UUID,
    payload: CropListingStatusUpdate,
    user: RequireFarmer,
    db: DbSession,
) -> CropListingRead:
    return await crop_service.update_listing_status(db, user, listing_id, payload)


@router.delete("/listings/{listing_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_listing(
    listing_id: uuid.UUID,
    user: RequireFarmer,
    db: DbSession,
) -> None:
    await crop_service.delete_listing(db, user, listing_id)


@router.post("/uploads/image", response_model=ImageUploadResponse)
async def upload_listing_image(
    user: RequireFarmer,
    file: UploadFile,
) -> ImageUploadResponse:
    _ = user
    image_url = await save_listing_image(file)
    return ImageUploadResponse(image_url=image_url)
