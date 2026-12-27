"""Audited moderation operations for administrators."""

import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.constants import ListingStatus, UserRole
from app.models.auth_session import AuthSession
from app.models.crop_listing import CropListing
from app.models.governance import AdminAuditEvent, ModerationReport
from app.models.mandi_price import MandiPrice
from app.models.user import User
from app.schemas.admin import (
    AdminListingRead,
    AdminOverview,
    AdminUserRead,
    AuditRead,
    ReportCreate,
    ReportRead,
    ReportResolve,
)
from app.schemas.common import PaginatedResponse
from app.services.mandi_service import mandi_service
from app.utils.pagination import build_paginated_response


def _error(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def _value(item) -> str:
    return str(getattr(item, "value", item))


async def _paginate(db: AsyncSession, query, order_by, page: int, page_size: int, convert, model):
    total = await db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = (
        await db.execute(query.order_by(*order_by).offset((page - 1) * page_size).limit(page_size))
    ).scalars().all()
    items = [convert(row) for row in rows]
    return PaginatedResponse[model](**build_paginated_response(items, total, page, page_size))


class AdminService:
    def _audit(self, db, actor: User, action: str, target_type: str, target_id: uuid.UUID, reason: str) -> None:
        db.add(
            AdminAuditEvent(
                actor_id=actor.id, action=action, target_type=target_type, target_id=target_id, reason=reason
            )
        )

    async def overview(self, db: AsyncSession) -> AdminOverview:
        roles = await db.execute(select(User.role, func.count(User.id)).group_by(User.role))
        listings = await db.execute(select(CropListing.status, func.count(CropListing.id)).group_by(CropListing.status))
        return AdminOverview(
            users_by_role={_value(role): count for role, count in roles.all()},
            suspended_users=await db.scalar(select(func.count(User.id)).where(User.is_active.is_(False))) or 0,
            listings_by_status={_value(item): count for item, count in listings.all()},
            hidden_listings=await db.scalar(
                select(func.count(CropListing.id)).where(CropListing.hidden_at.is_not(None))
            ) or 0,
            open_reports=await db.scalar(
                select(func.count(ModerationReport.id)).where(ModerationReport.status == "open")
            ) or 0,
            market_data_rows=await db.scalar(select(func.count(MandiPrice.id))) or 0,
            market_sources=await mandi_service.source_status(db),
            weather_provider=get_settings().WEATHER_PROVIDER,
        )

    async def list_users(self, db: AsyncSession, search: str | None, page: int, page_size: int):
        query = select(User)
        if search:
            query = query.where(User.email.ilike(f"%{search.strip()}%"))
        return await _paginate(
            db, query, (User.created_at.desc(), User.id), page, page_size,
            lambda user: AdminUserRead(
                id=user.id, email=user.email, role=_value(user.role),
                is_active=user.is_active, created_at=user.created_at,
            ),
            AdminUserRead,
        )

    async def set_user_active(
        self, db: AsyncSession, actor: User, user_id: uuid.UUID, active: bool, reason: str
    ) -> AdminUserRead:
        if user_id == actor.id:
            raise _error(status.HTTP_409_CONFLICT, "Administrators cannot change their own account")
        target = await db.get(User, user_id)
        if target is None:
            raise _error(status.HTTP_404_NOT_FOUND, "User not found")
        # Admin accounts are managed only by the operator command, which prevents a lockout.
        if target.role == UserRole.ADMIN:
            raise _error(status.HTTP_409_CONFLICT, "Administrator accounts cannot be changed here")
        target.is_active = active
        if not active:
            await db.execute(
                update(AuthSession)
                .where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
                .values(revoked_at=datetime.now(timezone.utc), revoke_reason="account_inactive")
            )
        self._audit(db, actor, "user.reactivate" if active else "user.suspend", "user", user_id, reason)
        await db.commit()
        return AdminUserRead(
            id=target.id, email=target.email, role=_value(target.role),
            is_active=target.is_active, created_at=target.created_at,
        )

    def _listing_read(self, listing: CropListing) -> AdminListingRead:
        return AdminListingRead(
            id=listing.id, title=listing.title, status=_value(listing.status),
            farmer_name=listing.farmer.display_name, hidden_at=listing.hidden_at,
            hidden_reason=listing.hidden_reason, created_at=listing.created_at,
        )

    async def list_listings(self, db: AsyncSession, search: str | None, page: int, page_size: int):
        # Drafts are private to their farmer and are not part of moderation.
        query = select(CropListing).options(selectinload(CropListing.farmer)).where(
            CropListing.status != ListingStatus.DRAFT
        )
        if search:
            query = query.where(CropListing.title.ilike(f"%{search.strip()}%"))
        return await _paginate(
            db, query, (CropListing.created_at.desc(), CropListing.id), page, page_size,
            self._listing_read, AdminListingRead,
        )

    async def set_listing_hidden(
        self, db: AsyncSession, actor: User, listing_id: uuid.UUID, hidden: bool, reason: str
    ) -> AdminListingRead:
        listing = (
            await db.execute(
                select(CropListing).options(selectinload(CropListing.farmer)).where(CropListing.id == listing_id)
            )
        ).scalar_one_or_none()
        if listing is None or listing.status == ListingStatus.DRAFT:
            raise _error(status.HTTP_404_NOT_FOUND, "Listing not found")
        listing.hidden_at = datetime.now(timezone.utc) if hidden else None
        listing.hidden_reason = reason if hidden else None
        self._audit(db, actor, "listing.hide" if hidden else "listing.restore", "listing", listing_id, reason)
        await db.commit()
        return self._listing_read(listing)

    async def create_report(self, db: AsyncSession, user: User, payload: ReportCreate) -> None:
        listing = await db.get(CropListing, payload.listing_id)
        if listing is None or listing.status != ListingStatus.ACTIVE or listing.hidden_at is not None:
            raise _error(status.HTTP_404_NOT_FOUND, "Listing not found")
        duplicate = await db.scalar(
            select(ModerationReport.id).where(
                ModerationReport.reporter_id == user.id,
                ModerationReport.listing_id == listing.id,
                ModerationReport.status == "open",
            )
        )
        if duplicate is None:
            db.add(ModerationReport(reporter_id=user.id, listing_id=listing.id, reason=payload.reason, status="open"))
            await db.commit()

    async def list_reports(self, db: AsyncSession, status_filter: str | None, page: int, page_size: int):
        query = select(ModerationReport)
        if status_filter:
            query = query.where(ModerationReport.status == status_filter)
        result = await _paginate(
            db, query, (ModerationReport.created_at.desc(), ModerationReport.id), page, page_size,
            lambda row: row, object,
        )
        ids = [row.listing_id for row in result.items]
        titles = dict(
            (await db.execute(select(CropListing.id, CropListing.title).where(CropListing.id.in_(ids)))).all()
        )
        items = [self._report_read(row, titles[row.listing_id]) for row in result.items]
        return PaginatedResponse[ReportRead](
            items=items, total=result.total, page=result.page, page_size=result.page_size, pages=result.pages
        )

    def _report_read(self, row: ModerationReport, title: str) -> ReportRead:
        return ReportRead(
            id=row.id, listing_id=row.listing_id, listing_title=title, reason=row.reason, status=row.status,
            resolution_note=row.resolution_note, created_at=row.created_at, resolved_at=row.resolved_at,
        )

    async def resolve_report(
        self, db: AsyncSession, actor: User, report_id: uuid.UUID, payload: ReportResolve
    ) -> ReportRead:
        report = await db.get(ModerationReport, report_id)
        if report is None:
            raise _error(status.HTTP_404_NOT_FOUND, "Report not found")
        if report.status != "open":
            raise _error(status.HTTP_409_CONFLICT, "Report is already closed")
        report.status = payload.status
        report.resolution_note = payload.note
        report.resolved_by = actor.id
        report.resolved_at = datetime.now(timezone.utc)
        self._audit(db, actor, f"report.{payload.status}", "report", report_id, payload.note)
        await db.commit()
        title = await db.scalar(select(CropListing.title).where(CropListing.id == report.listing_id))
        return self._report_read(report, title)

    async def list_audit(self, db: AsyncSession, page: int, page_size: int):
        return await _paginate(
            db, select(AdminAuditEvent), (AdminAuditEvent.created_at.desc(), AdminAuditEvent.id), page, page_size,
            lambda row: AuditRead(
                id=row.id, actor_id=row.actor_id, action=row.action, target_type=row.target_type,
                target_id=row.target_id, reason=row.reason, created_at=row.created_at,
            ),
            AuditRead,
        )


admin_service = AdminService()
