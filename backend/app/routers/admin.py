"""Administrator, abuse report and knowledge search endpoints."""

import uuid
from typing import Literal

from fastapi import APIRouter, HTTPException, Path, Query, status
from sqlalchemy import func, select
from app.models.crop_category import CropCategory
from app.models.governance import AdminAuditEvent
from app.schemas.crop import CropCategoryRead

from app.core.dependencies import CurrentUser, DbSession, RequireAdmin
from app.schemas.admin import (
    AdminListingRead,
    AdminOverview,
    AdminUserRead,
    AuditRead,
    KnowledgeSearchResult,
    KnowledgeDocumentWrite,
    KnowledgeDocumentRead,
    KnowledgeResourceRead,
    MandiExportImport,
    MandiImportSummary,
    CategoryCreate,
    ModerationAction,
    ReportCreate,
    ReportRead,
    ReportResolve,
)
from app.schemas.common import PaginatedResponse
from app.schemas.mandi import MandiSyncStatus
from app.core.config import get_settings
from app.services import knowledge_service
from app.services.admin_service import admin_service
from app.services.auth_rate_limiter import enforce_rate_limit
from app.services.agmarknet_sync import read_export, SOURCE, LICENCE, REFERENCE
from app.services.mandi_import import ImportFormatError, import_prices
from app.services.mandi_daily_sync import SyncFailure, SyncUnavailable, synchronize, sync_status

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


@router.get("/knowledge", response_model=PaginatedResponse[KnowledgeDocumentRead])
async def list_knowledge(_admin: RequireAdmin, db: DbSession, page: int = PageNumber, page_size: int = PageSize):
    return await knowledge_service.list_documents(db, page, page_size)


@router.post("/knowledge")
async def import_knowledge(payload: KnowledgeDocumentWrite, admin: RequireAdmin, db: DbSession):
    values = payload.model_dump(exclude={"permissions_confirmed", "reason"})
    try:
        count = await knowledge_service.ingest(db, **values, actor_id=admin.id, reason=payload.reason)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    return {"chunks": count}


@router.post("/knowledge/{document_id}/remove", status_code=status.HTTP_204_NO_CONTENT)
async def remove_knowledge(document_id: uuid.UUID, payload: ModerationAction, admin: RequireAdmin, db: DbSession):
    await knowledge_service.remove_document(db, document_id, admin.id, payload.reason)


@router.post("/market-data/import", response_model=MandiImportSummary)
async def import_market_export(payload: MandiExportImport, admin: RequireAdmin, db: DbSession):
    try:
        normalized = read_export(payload.csv_text.encode("utf-8"), payload.unit)
        return await import_prices(db, normalized, source=SOURCE, licence=LICENCE, reference=REFERENCE,
                                   actor_id=admin.id, reason=payload.reason)
    except ImportFormatError as exc:
        raise HTTPException(422, str(exc)) from None


@router.get("/market-data/sync", response_model=MandiSyncStatus)
async def market_sync_status(_admin: RequireAdmin, db: DbSession):
    return await sync_status(db)


@router.post("/market-data/sync", response_model=MandiSyncStatus)
async def trigger_market_sync(payload: ModerationAction, admin: RequireAdmin):
    try:
        return await synchronize(get_settings(), actor_id=admin.id, reason=payload.reason)
    except SyncUnavailable as exc:
        raise HTTPException(409, str(exc)) from None
    except SyncFailure as exc:
        raise HTTPException(503, str(exc)) from None


@router.post("/categories", response_model=CropCategoryRead, status_code=status.HTTP_201_CREATED)
async def add_category(payload: CategoryCreate, admin: RequireAdmin, db: DbSession):
    # Do not rename or delete referenced categories; avoid ambiguous commodity
    # matching between a category's display name and another category's slug.
    await db.execute(select(func.pg_advisory_xact_lock(func.hashtext("crop-category-admin"))))
    aliases = {payload.name.casefold(), payload.slug}
    exists = await db.scalar(select(CropCategory.id).where(
        func.lower(CropCategory.name).in_(aliases) | func.lower(CropCategory.slug).in_(aliases)).limit(1))
    if exists:
        raise HTTPException(409, "A matching crop category already exists")
    category = CropCategory(name=payload.name, slug=payload.slug)
    db.add(category)
    await db.flush()
    db.add(AdminAuditEvent(actor_id=admin.id, action="category_create", target_type="crop_category", target_id=category.id, reason=payload.reason))
    await db.commit()
    return CropCategoryRead.model_validate(category)


@reports_router.post("", status_code=status.HTTP_204_NO_CONTENT)
async def report_listing(payload: ReportCreate, user: CurrentUser, db: DbSession) -> None:
    await enforce_rate_limit(db, scope="report", identity=str(user.id), limit=10, window_seconds=3600)
    await admin_service.create_report(db, user, payload)


@knowledge_router.get("/search", response_model=KnowledgeSearchResult)
async def search_knowledge(_user: CurrentUser, db: DbSession, q: str = Query(min_length=2, max_length=200),
                           crop: str | None = Query(default=None, max_length=128),
                           category: str | None = Query(default=None, max_length=64)):
    return await knowledge_service.search(db, q, crop, category)


@knowledge_router.get("/resources", response_model=PaginatedResponse[KnowledgeDocumentRead])
async def list_knowledge_resources(_user: CurrentUser, db: DbSession, page: int = PageNumber,
                                  page_size: int = PageSize, category: str | None = Query(default=None, max_length=64)):
    return await knowledge_service.list_resources(db, page, page_size, category)


@knowledge_router.get("/resources/{source_key}", response_model=KnowledgeResourceRead)
async def get_knowledge_resource(_user: CurrentUser, db: DbSession,
                                 source_key: str = Path(min_length=1, max_length=128, pattern=r"^[a-zA-Z0-9_.-]+$")):
    return await knowledge_service.get_resource(db, source_key)
