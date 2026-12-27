"""Participant-scoped purchase inquiries with atomic notifications, and favorites."""

import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import ListingStatus, UserRole
from app.models.buyer import Buyer
from app.models.crop_listing import CropListing
from app.models.farmer import Farmer
from app.models.notification import Notification
from app.models.purchase_inquiry import Favorite, PurchaseInquiry
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.crop import CropListingRead
from app.schemas.inquiry import InquiryCreate, InquiryRead, InquiryRespond
from app.utils.pagination import build_paginated_response


def _error(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def _is_public(listing: CropListing) -> bool:
    return listing.status == ListingStatus.ACTIVE and listing.hidden_at is None


class InquiryService:
    async def _buyer(self, db: AsyncSession, user: User) -> Buyer:
        buyer = (await db.execute(select(Buyer).where(Buyer.user_id == user.id))).scalar_one_or_none()
        if buyer is None:
            raise _error(status.HTTP_403_FORBIDDEN, "Buyer profile required")
        return buyer

    def _scoped(self, user: User):
        """Only the inquiry's buyer and the listing's farmer can see it."""

        query = (
            select(PurchaseInquiry)
            .join(CropListing, CropListing.id == PurchaseInquiry.listing_id)
            .options(
                selectinload(PurchaseInquiry.listing).selectinload(CropListing.farmer),
                selectinload(PurchaseInquiry.buyer),
            )
        )
        if user.role == UserRole.BUYER:
            return query.join(Buyer, Buyer.id == PurchaseInquiry.buyer_id).where(Buyer.user_id == user.id)
        if user.role == UserRole.FARMER:
            return query.join(Farmer, Farmer.id == CropListing.farmer_id).where(Farmer.user_id == user.id)
        raise _error(status.HTTP_403_FORBIDDEN, "Requires buyer role")

    async def _get(self, db: AsyncSession, user: User, inquiry_id: uuid.UUID, *, lock: bool = False):
        query = self._scoped(user).where(PurchaseInquiry.id == inquiry_id)
        query = query.execution_options(populate_existing=True)
        if lock:
            query = query.with_for_update(of=PurchaseInquiry)
        inquiry = (await db.execute(query)).scalar_one_or_none()
        if inquiry is None:
            raise _error(status.HTTP_404_NOT_FOUND, "Inquiry not found")
        return inquiry

    def _to_read(self, inquiry: PurchaseInquiry, user: User) -> InquiryRead:
        if user.role == UserRole.BUYER:
            counterpart = inquiry.listing.farmer
        else:
            counterpart = inquiry.buyer
        return InquiryRead(
            id=inquiry.id,
            listing_id=inquiry.listing_id,
            listing_title=inquiry.listing.title,
            quantity=inquiry.quantity,
            unit=inquiry.unit,
            proposed_price=inquiry.proposed_price,
            asking_price=inquiry.asking_price,
            note=inquiry.note,
            pickup_timeframe=inquiry.pickup_timeframe,
            status=inquiry.status,
            farmer_response=inquiry.farmer_response,
            responded_at=inquiry.responded_at,
            created_at=inquiry.created_at,
            updated_at=inquiry.updated_at,
            counterpart_user_id=counterpart.user_id,
            counterpart_name=counterpart.display_name,
        )

    def _notify(self, db: AsyncSession, recipient: uuid.UUID, event: str, inquiry: PurchaseInquiry) -> None:
        """Staged in the caller's transaction, so the event and the change commit together."""

        db.add(
            Notification(
                user_id=recipient,
                type=f"inquiry.{event}",
                payload={"inquiry_id": str(inquiry.id), "listing_id": str(inquiry.listing_id)},
                is_read=False,
            )
        )

    async def create(self, db: AsyncSession, user: User, key: str, payload: InquiryCreate):
        """Return ``(inquiry, created)``. A retried key returns the original inquiry."""

        buyer = await self._buyer(db, user)
        buyer_id = buyer.id
        existing = await self._by_key(db, buyer_id, key)
        if existing is not None:
            return await self._replay(db, user, existing, payload), False

        listing = (
            await db.execute(
                select(CropListing).options(selectinload(CropListing.farmer))
                .where(CropListing.id == payload.listing_id)
            )
        ).scalar_one_or_none()
        if listing is None or not _is_public(listing):
            raise _error(status.HTTP_404_NOT_FOUND, "Listing not found")
        if listing.farmer.user_id == user.id:
            raise _error(status.HTTP_400_BAD_REQUEST, "Cannot inquire about your own listing")
        if payload.quantity > listing.quantity:
            raise _error(422, "Requested quantity exceeds the listed quantity")

        inquiry = PurchaseInquiry(
            id=uuid.uuid4(),
            buyer_id=buyer_id,
            idempotency_key=key,
            unit=listing.unit,
            asking_price=listing.price_per_unit,
            status="pending",
            **payload.model_dump(),
        )
        db.add(inquiry)
        self._notify(db, listing.farmer.user_id, "created", inquiry)
        try:
            await db.commit()
        except IntegrityError:
            # A concurrent retry with the same key won the insert.
            await db.rollback()
            existing = await self._by_key(db, buyer_id, key)
            if existing is None:
                raise
            return await self._replay(db, user, existing, payload), False
        return self._to_read(await self._get(db, user, inquiry.id), user), True

    async def _by_key(self, db: AsyncSession, buyer_id: uuid.UUID, key: str) -> PurchaseInquiry | None:
        return (
            await db.execute(
                select(PurchaseInquiry).where(
                    PurchaseInquiry.buyer_id == buyer_id, PurchaseInquiry.idempotency_key == key
                )
            )
        ).scalar_one_or_none()

    async def _replay(self, db, user, existing: PurchaseInquiry, payload: InquiryCreate) -> InquiryRead:
        sent = payload.model_dump()
        if any(getattr(existing, name) != value for name, value in sent.items()):
            raise _error(
                status.HTTP_409_CONFLICT, "Idempotency key was already used for a different request"
            )
        return self._to_read(await self._get(db, user, existing.id), user)

    async def list(self, db: AsyncSession, user: User, page: int, page_size: int, status_filter: str | None):
        query = self._scoped(user)
        if status_filter:
            query = query.where(PurchaseInquiry.status == status_filter)
        total = await db.scalar(select(func.count()).select_from(query.options().subquery())) or 0
        rows = (
            await db.execute(
                query.order_by(PurchaseInquiry.created_at.desc(), PurchaseInquiry.id)
                .offset((page - 1) * page_size).limit(page_size)
            )
        ).scalars().all()
        items = [self._to_read(row, user) for row in rows]
        return PaginatedResponse[InquiryRead](**build_paginated_response(items, total, page, page_size))

    async def get(self, db: AsyncSession, user: User, inquiry_id: uuid.UUID) -> InquiryRead:
        return self._to_read(await self._get(db, user, inquiry_id), user)

    async def respond(self, db: AsyncSession, user: User, inquiry_id: uuid.UUID, payload: InquiryRespond):
        inquiry = await self._get(db, user, inquiry_id, lock=True)
        event = "declined" if payload.decline else "responded"
        self._require(inquiry, {"pending"})
        inquiry.status = event
        inquiry.farmer_response = payload.message
        inquiry.responded_at = datetime.now(timezone.utc)
        self._notify(db, inquiry.buyer.user_id, event, inquiry)
        return await self._finish(db, user, inquiry_id)

    async def withdraw(self, db: AsyncSession, user: User, inquiry_id: uuid.UUID):
        inquiry = await self._get(db, user, inquiry_id, lock=True)
        self._require(inquiry, {"pending", "responded"})
        inquiry.status = "withdrawn"
        self._notify(db, inquiry.listing.farmer.user_id, "withdrawn", inquiry)
        return await self._finish(db, user, inquiry_id)

    async def close(self, db: AsyncSession, user: User, inquiry_id: uuid.UUID):
        inquiry = await self._get(db, user, inquiry_id, lock=True)
        self._require(inquiry, {"responded"})
        inquiry.status = "closed"
        other = inquiry.listing.farmer.user_id if user.role == UserRole.BUYER else inquiry.buyer.user_id
        self._notify(db, other, "closed", inquiry)
        return await self._finish(db, user, inquiry_id)

    def _require(self, inquiry: PurchaseInquiry, allowed: set[str]) -> None:
        if inquiry.status not in allowed:
            raise _error(status.HTTP_409_CONFLICT, "Inquiry cannot change from its current status")

    async def _finish(self, db: AsyncSession, user: User, inquiry_id: uuid.UUID) -> InquiryRead:
        await db.commit()
        return self._to_read(await self._get(db, user, inquiry_id), user)

    # Favorites

    async def add_favorite(self, db: AsyncSession, user: User, listing_id: uuid.UUID) -> None:
        buyer_id = (await self._buyer(db, user)).id
        listing = await db.get(CropListing, listing_id)
        if listing is None or not _is_public(listing):
            raise _error(status.HTTP_404_NOT_FOUND, "Listing not found")
        existing = await db.scalar(
            select(Favorite.id).where(Favorite.buyer_id == buyer_id, Favorite.listing_id == listing_id)
        )
        if existing is None:
            db.add(Favorite(buyer_id=buyer_id, listing_id=listing_id))
            await db.commit()

    async def remove_favorite(self, db: AsyncSession, user: User, listing_id: uuid.UUID) -> None:
        buyer_id = (await self._buyer(db, user)).id
        favorite = (
            await db.execute(
                select(Favorite).where(Favorite.buyer_id == buyer_id, Favorite.listing_id == listing_id)
            )
        ).scalar_one_or_none()
        if favorite is not None:
            await db.delete(favorite)
            await db.commit()

    async def list_favorites(self, db: AsyncSession, user: User, page: int, page_size: int):
        buyer_id = (await self._buyer(db, user)).id
        conditions = [
            Favorite.buyer_id == buyer_id,
            CropListing.status == ListingStatus.ACTIVE,
            CropListing.hidden_at.is_(None),
        ]
        total = await db.scalar(
            select(func.count(Favorite.id)).join(CropListing, CropListing.id == Favorite.listing_id)
            .where(*conditions)
        ) or 0
        rows = (
            await db.execute(
                select(CropListing).join(Favorite, Favorite.listing_id == CropListing.id)
                .options(selectinload(CropListing.category), selectinload(CropListing.farmer))
                .where(*conditions)
                .order_by(Favorite.created_at.desc(), Favorite.id)
                .offset((page - 1) * page_size).limit(page_size)
            )
        ).scalars().all()
        items = [CropListingRead.model_validate(row) for row in rows]
        return PaginatedResponse[CropListingRead](**build_paginated_response(items, total, page, page_size))


inquiry_service = InquiryService()
