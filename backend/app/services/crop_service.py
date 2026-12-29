"""Marketplace listing and category service."""

import uuid
from decimal import Decimal

from fastapi import HTTPException, status
from geoalchemy2 import Geography
from sqlalchemy import asc, cast, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import ListingStatus, UserRole
from app.models.crop_category import CropCategory
from app.models.crop_listing import CropListing
from app.models.farmer import Farmer
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.crop import (
    CropCategoryRead,
    CropListingCreate,
    CropListingRead,
    CropListingStatusUpdate,
    CropListingUpdate,
    ListingAnalyticsRead,
    ListingSortField,
    SortOrder,
)
from app.utils.pagination import build_paginated_response
from app.utils.uploads import has_stored_listing_image


# Published coordinates are rounded to two decimals, roughly a kilometre.
PUBLIC_COORDINATE_DECIMALS = 2


def _public_point(latitude: float | None, longitude: float | None):
    if latitude is None or longitude is None:
        return None
    return func.ST_SetSRID(
        func.ST_MakePoint(
            round(longitude, PUBLIC_COORDINATE_DECIMALS), round(latitude, PUBLIC_COORDINATE_DECIMALS)
        ),
        4326,
    )


def _comparison_unit(unit: str | None, sort_by: ListingSortField, *bounds) -> str | None:
    normalized = unit.strip().lower() if unit else None
    if not normalized and (sort_by == ListingSortField.PRICE or any(value is not None for value in bounds)):
        raise HTTPException(status_code=422, detail="Choose a unit for price or quantity comparisons")
    return normalized or None


class CropService:
    _allowed_listing_transitions = {
        ListingStatus.DRAFT: {ListingStatus.ACTIVE, ListingStatus.ARCHIVED},
        ListingStatus.ACTIVE: {ListingStatus.SOLD, ListingStatus.ARCHIVED},
        ListingStatus.ARCHIVED: {ListingStatus.ACTIVE},
        ListingStatus.SOLD: set(),
    }

    async def list_categories(self, db: AsyncSession) -> list[CropCategoryRead]:
        result = await db.execute(select(CropCategory).where(CropCategory.mandi_only.is_(False)).order_by(CropCategory.name.asc()))
        categories = result.scalars().all()
        return [CropCategoryRead.model_validate(item) for item in categories]

    async def create_listing(
        self,
        db: AsyncSession,
        user: User,
        payload: CropListingCreate,
    ) -> CropListingRead:
        farmer = await self._get_farmer_for_user(db, user)
        await self._ensure_category_exists(db, payload.category_id)
        if payload.image_url is not None:
            self._ensure_image_exists(payload.image_url)
        listing = CropListing(
            farmer_id=farmer.id,
            category_id=payload.category_id,
            title=payload.title.strip(),
            description=payload.description,
            price_per_unit=payload.price_per_unit,
            quantity=payload.quantity,
            unit=payload.unit,
            status=payload.status,
            image_url=payload.image_url,
            public_point=_public_point(payload.public_latitude, payload.public_longitude),
            public_locality=payload.public_locality,
        )
        db.add(listing)
        await db.commit()
        return await self.get_listing(db, listing.id, user)

    async def get_listing(
        self,
        db: AsyncSession,
        listing_id: uuid.UUID,
        user: User | None = None,
    ) -> CropListingRead:
        listing = await self._get_listing_with_relations(db, listing_id)
        if listing is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found")
        if (listing.status != ListingStatus.ACTIVE or listing.hidden_at is not None) and not (
            user is not None
            and user.role == UserRole.FARMER
            and listing.farmer.user_id == user.id
        ):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found")
        return CropListingRead.model_validate(listing)

    async def update_listing(
        self,
        db: AsyncSession,
        user: User,
        listing_id: uuid.UUID,
        payload: CropListingUpdate,
    ) -> CropListingRead:
        listing = await self._get_owned_listing(db, user, listing_id)
        updates = payload.model_dump(exclude_unset=True)
        location_keys = {"public_latitude", "public_longitude"} & updates.keys()
        if location_keys:
            updates.pop("public_latitude", None)
            updates.pop("public_longitude", None)
            updates["public_point"] = _public_point(payload.public_latitude, payload.public_longitude)
        if listing.status == ListingStatus.SOLD and updates:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Sold listings cannot be edited")
        requested_status = updates.get("status")
        if requested_status is not None:
            self._ensure_transition_allowed(listing.status, requested_status)
        if "image_url" in updates and updates["image_url"] is not None:
            self._ensure_image_exists(updates["image_url"])
        if "category_id" in updates and updates["category_id"] is not None:
            await self._ensure_category_exists(db, updates["category_id"])
        for field, value in updates.items():
            setattr(listing, field, value)
        await db.commit()
        return await self.get_listing(db, listing_id, user)

    async def update_listing_status(
        self,
        db: AsyncSession,
        user: User,
        listing_id: uuid.UUID,
        payload: CropListingStatusUpdate,
    ) -> CropListingRead:
        listing = await self._get_owned_listing(db, user, listing_id)
        self._ensure_transition_allowed(listing.status, payload.status)
        listing.status = payload.status
        await db.commit()
        return await self.get_listing(db, listing_id, user)

    async def delete_listing(
        self,
        db: AsyncSession,
        user: User,
        listing_id: uuid.UUID,
    ) -> None:
        # Retain the row and all its relationships; sold records stay terminal.
        listing = await self._get_owned_listing(db, user, listing_id)
        self._ensure_transition_allowed(listing.status, ListingStatus.ARCHIVED)
        listing.status = ListingStatus.ARCHIVED
        await db.commit()

    def _ensure_transition_allowed(self, current: ListingStatus, target: ListingStatus) -> None:
        if target == current:
            return
        if target not in self._allowed_listing_transitions[current]:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Listing cannot transition from {current.value} to {target.value}",
            )

    def _ensure_image_exists(self, image_url: str) -> None:
        if not has_stored_listing_image(image_url):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Listing image does not exist in server upload storage",
            )

    async def browse_listings(
        self,
        db: AsyncSession,
        *,
        page: int,
        page_size: int,
        search: str | None,
        category_id: uuid.UUID | None,
        state: str | None,
        district: str | None,
        min_price: Decimal | None,
        max_price: Decimal | None,
        min_quantity: Decimal | None,
        max_quantity: Decimal | None,
        sort_by: ListingSortField,
        sort_order: SortOrder,
        latitude: float | None = None,
        longitude: float | None = None,
        radius_km: float | None = None,
        unit: str | None = None,
    ) -> PaginatedResponse[CropListingRead]:
        unit = _comparison_unit(unit, sort_by, min_price, max_price, min_quantity, max_quantity)
        if (latitude is None) != (longitude is None):
            raise HTTPException(status_code=422, detail="Latitude and longitude go together")
        has_origin = latitude is not None
        if not has_origin and (radius_km is not None or sort_by == ListingSortField.DISTANCE):
            raise HTTPException(status_code=422, detail="Distance search needs a location")
        query = select(CropListing).options(
            selectinload(CropListing.category),
            selectinload(CropListing.farmer),
        )
        count_query = select(func.count()).select_from(CropListing)

        filters = []
        # Marketplace browse is a public feed; drafts, sold and archived records
        # are accessible only through the farmer-scoped management endpoint.
        filters.append(CropListing.status == ListingStatus.ACTIVE)
        filters.append(CropListing.hidden_at.is_(None))
        if unit:
            filters.append(func.lower(func.trim(CropListing.unit)) == unit)
        distance = None
        if has_origin:
            origin = cast(func.ST_SetSRID(func.ST_MakePoint(longitude, latitude), 4326), Geography(srid=4326))
            listing_point = cast(CropListing.public_point, Geography(srid=4326))
            distance = func.ST_Distance(listing_point, origin)
            if radius_km is not None:
                filters.append(func.ST_DWithin(listing_point, origin, radius_km * 1000))
            query = query.add_columns(distance.label("distance_m"))
        if category_id is not None:
            filters.append(CropListing.category_id == category_id)
        if min_price is not None:
            filters.append(CropListing.price_per_unit >= min_price)
        if max_price is not None:
            filters.append(CropListing.price_per_unit <= max_price)
        if min_quantity is not None:
            filters.append(CropListing.quantity >= min_quantity)
        if max_quantity is not None:
            filters.append(CropListing.quantity <= max_quantity)
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(
                or_(
                    CropListing.title.ilike(pattern),
                    CropListing.description.ilike(pattern),
                )
            )
        if state or district:
            query = query.join(Farmer, CropListing.farmer_id == Farmer.id)
            count_query = count_query.join(Farmer, CropListing.farmer_id == Farmer.id)
        if state:
            filters.append(Farmer.state.ilike(state.strip()))
        if district:
            filters.append(Farmer.district.ilike(district.strip()))

        if filters:
            query = query.where(*filters)
            count_query = count_query.where(*filters)

        sort_column = {
            ListingSortField.CREATED_AT: CropListing.created_at,
            ListingSortField.PRICE: CropListing.price_per_unit,
            ListingSortField.TITLE: CropListing.title,
            ListingSortField.DISTANCE: distance,
        }[sort_by]
        order_fn = desc if sort_order == SortOrder.DESC else asc
        ordering = order_fn(sort_column)
        if sort_by == ListingSortField.DISTANCE:
            ordering = ordering.nulls_last()
        query = query.order_by(ordering, CropListing.id.asc())

        total_result = await db.execute(count_query)
        total = int(total_result.scalar_one())
        offset = (page - 1) * page_size
        result = await db.execute(query.offset(offset).limit(page_size))
        items = []
        for row in result.unique().all():
            item = CropListingRead.model_validate(row[0])
            item.hidden_reason = None
            if has_origin and row[1] is not None:
                item.distance_km = round(row[1] / 1000, 1)
            items.append(item)
        payload = build_paginated_response(items, total, page, page_size)
        return PaginatedResponse[CropListingRead](**payload)

    async def list_my_listings(
        self,
        db: AsyncSession,
        user: User,
        *,
        page: int,
        page_size: int,
        status_filter: ListingStatus | None,
        search: str | None,
        sort_by: ListingSortField,
        sort_order: SortOrder,
        unit: str | None = None,
    ) -> PaginatedResponse[CropListingRead]:
        unit = _comparison_unit(unit, sort_by)
        farmer = await self._get_farmer_for_user(db, user)
        query = (
            select(CropListing)
            .options(selectinload(CropListing.category), selectinload(CropListing.farmer))
            .where(CropListing.farmer_id == farmer.id)
        )
        count_query = (
            select(func.count())
            .select_from(CropListing)
            .where(CropListing.farmer_id == farmer.id)
        )
        filters = []
        if unit:
            filters.append(func.lower(func.trim(CropListing.unit)) == unit)
        if status_filter is not None:
            filters.append(CropListing.status == status_filter)
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(
                or_(
                    CropListing.title.ilike(pattern),
                    CropListing.description.ilike(pattern),
                )
            )
        if filters:
            query = query.where(*filters)
            count_query = count_query.where(*filters)

        sort_column = {
            ListingSortField.CREATED_AT: CropListing.created_at,
            ListingSortField.PRICE: CropListing.price_per_unit,
            ListingSortField.TITLE: CropListing.title,
        }[sort_by]
        order_fn = desc if sort_order == SortOrder.DESC else asc
        query = query.order_by(order_fn(sort_column), CropListing.id.asc())

        total_result = await db.execute(count_query)
        total = int(total_result.scalar_one())
        offset = (page - 1) * page_size
        result = await db.execute(query.offset(offset).limit(page_size))
        listings = result.scalars().unique().all()
        items = [CropListingRead.model_validate(item) for item in listings]
        payload = build_paginated_response(items, total, page, page_size)
        return PaginatedResponse[CropListingRead](**payload)

    async def get_analytics(self, db: AsyncSession, user: User) -> ListingAnalyticsRead:
        farmer = await self._get_farmer_for_user(db, user)
        base_filter = CropListing.farmer_id == farmer.id

        total = await self._count(db, base_filter)
        active = await self._count(db, base_filter, ListingStatus.ACTIVE)
        draft = await self._count(db, base_filter, ListingStatus.DRAFT)
        sold = await self._count(db, base_filter, ListingStatus.SOLD)

        unit_column = func.lower(func.trim(CropListing.unit))
        groups = (await db.execute(
            select(unit_column, func.sum(CropListing.quantity), func.avg(CropListing.price_per_unit))
            .where(base_filter).group_by(unit_column).order_by(unit_column)
        )).all()
        return ListingAnalyticsRead(
            total_listings=total,
            active_listings=active,
            draft_listings=draft,
            sold_listings=sold,
            total_quantity_listed=groups[0][1] if len(groups) == 1 else (Decimal(0) if not groups else None),
            average_price=groups[0][2] if len(groups) == 1 else None,
            by_unit=[{"unit": unit, "total_quantity": quantity, "average_price": price} for unit, quantity, price in groups],
        )

    async def _count(
        self,
        db: AsyncSession,
        base_filter,
        status: ListingStatus | None = None,
    ) -> int:
        query = select(func.count()).select_from(CropListing).where(base_filter)
        if status is not None:
            query = query.where(CropListing.status == status)
        result = await db.execute(query)
        return int(result.scalar_one())

    async def _get_listing_with_relations(
        self,
        db: AsyncSession,
        listing_id: uuid.UUID,
    ) -> CropListing | None:
        result = await db.execute(
            select(CropListing)
            .options(selectinload(CropListing.category), selectinload(CropListing.farmer))
            .where(CropListing.id == listing_id)
        )
        return result.scalar_one_or_none()

    async def _get_owned_listing(
        self,
        db: AsyncSession,
        user: User,
        listing_id: uuid.UUID,
    ) -> CropListing:
        farmer = await self._get_farmer_for_user(db, user)
        result = await db.execute(
            select(CropListing).where(
                CropListing.id == listing_id,
                CropListing.farmer_id == farmer.id,
            ).with_for_update().execution_options(populate_existing=True)
        )
        listing = result.scalar_one_or_none()
        if listing is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found")
        return listing

    async def _get_farmer_for_user(self, db: AsyncSession, user: User) -> Farmer:
        result = await db.execute(select(Farmer).where(Farmer.user_id == user.id))
        farmer = result.scalar_one_or_none()
        if farmer is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Farmer profile required",
            )
        return farmer

    async def _ensure_category_exists(self, db: AsyncSession, category_id: uuid.UUID) -> None:
        result = await db.execute(select(CropCategory.id).where(CropCategory.id == category_id, CropCategory.mandi_only.is_(False)))
        if result.scalar_one_or_none() is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid category")


crop_service = CropService()
