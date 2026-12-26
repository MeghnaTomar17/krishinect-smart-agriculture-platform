"""Mandi price query service."""

import uuid
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.crop_category import CropCategory
from app.models.mandi_price import MandiPrice
from app.schemas.common import PaginatedResponse
from app.schemas.crop import CropCategoryRead
from app.schemas.mandi import (
    MandiDashboardCard,
    MandiFilterOptions,
    MandiPriceRead,
    MandiTrendPoint,
    MandiTrendRead,
)
from app.utils.pagination import build_paginated_response


class MandiService:
    async def list_prices(
        self,
        db: AsyncSession,
        *,
        page: int,
        page_size: int,
        state: str | None,
        district: str | None,
        crop_id: uuid.UUID | None,
        crop_slug: str | None,
        from_date: date | None,
        to_date: date | None,
    ) -> PaginatedResponse[MandiPriceRead]:
        query = select(MandiPrice).options(selectinload(MandiPrice.crop))
        count_query = select(func.count()).select_from(MandiPrice)
        filters = self._build_filters(state, district, crop_id, crop_slug, from_date, to_date)

        if crop_slug:
            query = query.join(CropCategory, MandiPrice.crop_id == CropCategory.id)
            count_query = count_query.join(CropCategory, MandiPrice.crop_id == CropCategory.id)

        if filters:
            query = query.where(*filters)
            count_query = count_query.where(*filters)

        query = query.order_by(desc(MandiPrice.price_date), MandiPrice.state.asc())
        total_result = await db.execute(count_query)
        total = int(total_result.scalar_one())
        offset = (page - 1) * page_size
        result = await db.execute(query.offset(offset).limit(page_size))
        records = result.scalars().unique().all()
        items = [MandiPriceRead.model_validate(item) for item in records]
        payload = build_paginated_response(items, total, page, page_size)
        return PaginatedResponse[MandiPriceRead](**payload)

    async def get_filter_options(self, db: AsyncSession) -> MandiFilterOptions:
        states_result = await db.execute(
            select(MandiPrice.state).distinct().order_by(MandiPrice.state.asc())
        )
        districts_result = await db.execute(
            select(MandiPrice.district)
            .where(MandiPrice.district.is_not(None))
            .distinct()
            .order_by(MandiPrice.district.asc())
        )
        crops_result = await db.execute(select(CropCategory).order_by(CropCategory.name.asc()))
        return MandiFilterOptions(
            states=[row[0] for row in states_result.all()],
            districts=[row[0] for row in districts_result.all() if row[0]],
            crops=[CropCategoryRead.model_validate(item) for item in crops_result.scalars().all()],
        )

    async def get_history(
        self,
        db: AsyncSession,
        *,
        crop_id: uuid.UUID,
        state: str,
        district: str | None,
        days: int,
    ) -> MandiTrendRead:
        start_date = date.today() - timedelta(days=days)
        filters = [
            MandiPrice.crop_id == crop_id,
            MandiPrice.state.ilike(state.strip()),
            MandiPrice.price_date >= start_date,
        ]
        if district:
            filters.append(MandiPrice.district.ilike(district.strip()))

        result = await db.execute(
            select(MandiPrice)
            .where(*filters)
            .order_by(MandiPrice.price_date.asc())
        )
        records = result.scalars().all()
        points = [
            MandiTrendPoint(
                price_date=record.price_date,
                price_modal=record.price_modal,
                price_min=record.price_min,
                price_max=record.price_max,
            )
            for record in records
        ]
        return MandiTrendRead(
            crop_id=crop_id,
            state=state,
            district=district,
            points=points,
        )

    async def get_dashboard_cards(
        self,
        db: AsyncSession,
        *,
        state: str | None,
        limit: int,
    ) -> list[MandiDashboardCard]:
        latest_date_subq = (
            select(func.max(MandiPrice.price_date))
            .where(MandiPrice.state == MandiPrice.state)
            .correlate(MandiPrice)
            .scalar_subquery()
        )
        query = (
            select(MandiPrice)
            .options(selectinload(MandiPrice.crop))
            .order_by(desc(MandiPrice.price_date))
        )
        if state:
            query = query.where(MandiPrice.state.ilike(state.strip()))

        result = await db.execute(query.limit(limit * 3))
        records = result.scalars().unique().all()
        cards: list[MandiDashboardCard] = []
        seen: set[tuple[str, str | None, str]] = set()

        for record in records:
            if record.crop is None:
                continue
            key = (record.crop.slug, record.district, record.state)
            if key in seen:
                continue
            seen.add(key)

            previous = await self._previous_modal(
                db,
                crop_id=record.crop_id,
                state=record.state,
                district=record.district,
                before_date=record.price_date,
            )
            change_percent = None
            if previous is not None and previous > 0:
                change_percent = float((record.price_modal - previous) / previous * 100)

            cards.append(
                MandiDashboardCard(
                    crop_name=record.crop.name,
                    crop_slug=record.crop.slug,
                    state=record.state,
                    district=record.district,
                    latest_modal=record.price_modal,
                    previous_modal=previous,
                    change_percent=change_percent,
                    price_date=record.price_date,
                )
            )
            if len(cards) >= limit:
                break
        return cards

    async def _previous_modal(
        self,
        db: AsyncSession,
        *,
        crop_id: uuid.UUID,
        state: str,
        district: str | None,
        before_date: date,
    ) -> Decimal | None:
        filters = [
            MandiPrice.crop_id == crop_id,
            MandiPrice.state == state,
            MandiPrice.price_date < before_date,
        ]
        if district:
            filters.append(MandiPrice.district == district)
        result = await db.execute(
            select(MandiPrice.price_modal)
            .where(*filters)
            .order_by(desc(MandiPrice.price_date))
            .limit(1)
        )
        value = result.scalar_one_or_none()
        return value

    def _build_filters(
        self,
        state: str | None,
        district: str | None,
        crop_id: uuid.UUID | None,
        crop_slug: str | None,
        from_date: date | None,
        to_date: date | None,
    ) -> list:
        filters = []
        if state:
            filters.append(MandiPrice.state.ilike(state.strip()))
        if district:
            filters.append(MandiPrice.district.ilike(district.strip()))
        if crop_id:
            filters.append(MandiPrice.crop_id == crop_id)
        if crop_slug:
            filters.append(CropCategory.slug == crop_slug.strip().lower())
        if from_date:
            filters.append(MandiPrice.price_date >= from_date)
        if to_date:
            filters.append(MandiPrice.price_date <= to_date)
        return filters


mandi_service = MandiService()
