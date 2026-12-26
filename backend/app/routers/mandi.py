"""Mandi price endpoints."""

import uuid
from datetime import date

from fastapi import APIRouter, Query

from app.core.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from app.core.dependencies import DbSession
from app.schemas.common import PaginatedResponse
from app.schemas.mandi import (
    MandiDashboardCard,
    MandiFilterOptions,
    MandiPriceRead,
    MandiTrendRead,
)
from app.services.mandi_service import mandi_service

router = APIRouter()


@router.get("/prices", response_model=PaginatedResponse[MandiPriceRead])
async def list_mandi_prices(
    db: DbSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    state: str | None = Query(default=None, max_length=128),
    district: str | None = Query(default=None, max_length=128),
    crop_id: uuid.UUID | None = None,
    crop_slug: str | None = Query(default=None, max_length=128),
    from_date: date | None = None,
    to_date: date | None = None,
) -> PaginatedResponse[MandiPriceRead]:
    return await mandi_service.list_prices(
        db,
        page=page,
        page_size=page_size,
        state=state,
        district=district,
        crop_id=crop_id,
        crop_slug=crop_slug,
        from_date=from_date,
        to_date=to_date,
    )


@router.get("/filters", response_model=MandiFilterOptions)
async def get_mandi_filters(db: DbSession) -> MandiFilterOptions:
    return await mandi_service.get_filter_options(db)


@router.get("/history", response_model=MandiTrendRead)
async def get_mandi_history(
    db: DbSession,
    crop_id: uuid.UUID,
    state: str = Query(min_length=1, max_length=128),
    district: str | None = Query(default=None, max_length=128),
    days: int = Query(default=30, ge=1, le=365),
) -> MandiTrendRead:
    return await mandi_service.get_history(
        db,
        crop_id=crop_id,
        state=state,
        district=district,
        days=days,
    )


@router.get("/dashboard", response_model=list[MandiDashboardCard])
async def get_mandi_dashboard(
    db: DbSession,
    state: str | None = Query(default=None, max_length=128),
    limit: int = Query(default=6, ge=1, le=20),
) -> list[MandiDashboardCard]:
    return await mandi_service.get_dashboard_cards(db, state=state, limit=limit)
