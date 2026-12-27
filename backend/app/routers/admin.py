"""Administrator, abuse report and knowledge search endpoints."""

import uuid
from typing import Literal

from fastapi import APIRouter, Query, status

from app.core.dependencies import CurrentUser, DbSession, RequireAdmin
from app.schemas.admin import (
    AdminListingRead,
    AdminOverview,
    AdminUserRead,
    AuditRead,
    KnowledgeSearchResult,
    ModerationAction,
    ReportCreate,
    ReportRead,
    ReportResolve,
)
from app.schemas.common import PaginatedResponse
from app.services import knowledge_service
from app.services.admin_service import admin_service
from app.services.auth_rate_limiter import enforce_rate_limit

router = APIRouter()
reports_router = APIRouter()
knowledge_router = APIRouter()

PageNumber = Query(default=1, ge=1)
PageSize = Query(default=20, ge=1, le=100)


@router.get("/overview", response_model=AdminOverview)
async def overview(_admin: RequireAdmin, db: DbSession):
    return await admin_service.overview(db)


@router.get("/users", response_model=PaginatedResponse[AdminUserRead])
async def list_users(_admin: RequireAdmin, db: DbSession, search: str | None = Query(default=None, max_length=255),
                     page: int = PageNumber, page_size: int = PageSize):
    return await admin_service.list_users(db, search, page, page_size)


@router.post("/users/{user_id}/suspend", response_model=AdminUserRead)
async def suspend_user(user_id: uuid.UUID, payload: ModerationAction, admin: RequireAdmin, db: DbSession):
    return await admin_service.set_user_active(db, admin, user_id, False, payload.reason)


@router.post("/users/{user_id}/reactivate", response_model=AdminUserRead)
async def reactivate_user(user_id: uuid.UUID, payload: ModerationAction, admin: RequireAdmin, db: DbSession):
    return await admin_service.set_user_active(db, admin, user_id, True, payload.reason)


@router.get("/listings", response_model=PaginatedResponse[AdminListingRead])
async def list_listings(_admin: RequireAdmin, db: DbSession, search: str | None = Query(default=None, max_length=255),
                        page: int = PageNumber, page_size: int = PageSize):
    return await admin_service.list_listings(db, search, page, page_size)


@router.post("/listings/{listing_id}/hide", response_model=AdminListingRead)
async def hide_listing(listing_id: uuid.UUID, payload: ModerationAction, admin: RequireAdmin, db: DbSession):
    return await admin_service.set_listing_hidden(db, admin, listing_id, True, payload.reason)


@router.post("/listings/{listing_id}/restore", response_model=AdminListingRead)
async def restore_listing(listing_id: uuid.UUID, payload: ModerationAction, admin: RequireAdmin, db: DbSession):
    return await admin_service.set_listing_hidden(db, admin, listing_id, False, payload.reason)


@router.get("/reports", response_model=PaginatedResponse[ReportRead])
async def list_reports(_admin: RequireAdmin, db: DbSession,
                       status_filter: Literal["open", "resolved", "dismissed"] | None = Query(default=None, alias="status"),
                       page: int = PageNumber, page_size: int = PageSize):
    return await admin_service.list_reports(db, status_filter, page, page_size)


@router.post("/reports/{report_id}/resolve", response_model=ReportRead)
async def resolve_report(report_id: uuid.UUID, payload: ReportResolve, admin: RequireAdmin, db: DbSession):
    return await admin_service.resolve_report(db, admin, report_id, payload)


@router.get("/audit", response_model=PaginatedResponse[AuditRead])
async def list_audit(_admin: RequireAdmin, db: DbSession, page: int = PageNumber, page_size: int = PageSize):
    return await admin_service.list_audit(db, page, page_size)


@reports_router.post("", status_code=status.HTTP_204_NO_CONTENT)
async def report_listing(payload: ReportCreate, user: CurrentUser, db: DbSession) -> None:
    await enforce_rate_limit(db, scope="report", identity=str(user.id), limit=10, window_seconds=3600)
    await admin_service.create_report(db, user, payload)


@knowledge_router.get("/search", response_model=KnowledgeSearchResult)
async def search_knowledge(_user: CurrentUser, db: DbSession, q: str = Query(min_length=2, max_length=200),
                           crop: str | None = Query(default=None, max_length=128)):
    return await knowledge_service.search(db, q, crop)
