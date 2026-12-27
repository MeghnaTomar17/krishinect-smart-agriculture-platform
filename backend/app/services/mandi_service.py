"""Mandi price query service."""

import uuid
from datetime import date, timedelta
from decimal import Decimal

from geoalchemy2 import Geography
from geoalchemy2.shape import to_shape
from sqlalchemy import cast, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.database.seed import DEMO_SOURCE
from app.models.crop_category import CropCategory
from app.models.mandi_market import MandiImportRun, MandiMarket
from app.models.mandi_price import MandiPrice
from app.schemas.common import PaginatedResponse
from app.schemas.crop import CropCategoryRead
from app.schemas.mandi import (
    MandiDashboardCard,
    MandiFilterOptions,
    MandiNearbyMarket,
    MandiPriceRead,
    MandiSeries,
    MandiSourceStatus,
    MandiTrendPoint,
    MandiTrendRead,
)
from app.utils.pagination import build_paginated_response


STALE_AFTER_DAYS = 7


def _public_rows() -> list:
    """Demonstration rows are never shown by a production deployment."""

    if get_settings().APP_ENV != "production":
        return []
    return [or_(MandiPrice.source.is_(None), MandiPrice.source != DEMO_SOURCE)]


def _same_series(record: MandiPrice) -> list:
    return [
        MandiPrice.crop_id == record.crop_id,
        MandiPrice.state == record.state,
        MandiPrice.district.is_not_distinct_from(record.district),
        MandiPrice.mandi_name.is_not_distinct_from(record.mandi_name),
        MandiPrice.variety == record.variety,
        MandiPrice.unit.is_not_distinct_from(record.unit),
        MandiPrice.source.is_not_distinct_from(record.source),
    ]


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
        market: str | None = None,
        variety: str | None = None,
        unit: str | None = None,
    ) -> PaginatedResponse[MandiPriceRead]:
        query = select(MandiPrice).options(selectinload(MandiPrice.crop))
        count_query = select(func.count()).select_from(MandiPrice)
        filters = self._build_filters(state, district, crop_id, crop_slug, from_date, to_date) + _public_rows()
        # Typed text is matched literally, so "%" and "_" are not wildcards.
        if market and market.strip():
            filters.append(MandiPrice.mandi_name.icontains(market.strip(), autoescape=True))
        if variety and variety.strip():
            filters.append(MandiPrice.variety.icontains(variety.strip(), autoescape=True))
        if unit and unit.strip():
            filters.append(MandiPrice.unit == unit.strip().lower())

        if crop_slug:
            query = query.join(CropCategory, MandiPrice.crop_id == CropCategory.id)
            count_query = count_query.join(CropCategory, MandiPrice.crop_id == CropCategory.id)

        if filters:
            query = query.where(*filters)
            count_query = count_query.where(*filters)

        query = query.order_by(desc(MandiPrice.price_date), MandiPrice.state.asc(), MandiPrice.id)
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
        market_id: uuid.UUID | None = None,
        unit: str | None = None,
    ) -> MandiTrendRead:
        start_date = date.today() - timedelta(days=days)
        filters = [
            MandiPrice.crop_id == crop_id,
            MandiPrice.state.ilike(state.strip()),
            MandiPrice.price_date >= start_date,
            *_public_rows(),
        ]
        if district:
            filters.append(MandiPrice.district.ilike(district.strip()))
        if market_id:
            filters.append(MandiPrice.market_id == market_id)
        if unit:
            filters.append(MandiPrice.unit == unit)

        records = (
            await db.execute(select(MandiPrice).where(*filters).order_by(MandiPrice.price_date.asc()))
        ).scalars().all()

        def key(record):
            return (record.district, record.mandi_name, record.variety, record.unit, record.source)

        # A trend never mixes markets, varieties or units: use the most recently observed series.
        series = None
        series_count = len({key(record) for record in records})
        if records:
            latest = key(records[-1])
            records = [record for record in records if key(record) == latest]
            newest = records[-1]
            series = MandiSeries(
                mandi_name=newest.mandi_name,
                variety=newest.variety or None,
                unit=newest.unit,
                source=newest.source,
            )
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
            series=series,
            series_count=series_count,
        )

    async def get_dashboard_cards(
        self,
        db: AsyncSession,
        *,
        state: str | None,
        limit: int,
    ) -> list[MandiDashboardCard]:
        query = (
            select(MandiPrice)
            .options(selectinload(MandiPrice.crop))
            .where(*_public_rows())
            .order_by(desc(MandiPrice.price_date), MandiPrice.id)
        )
        if state:
            query = query.where(MandiPrice.state.ilike(state.strip()))

        records = (await db.execute(query.limit(limit * 10))).scalars().unique().all()
        cards: list[MandiDashboardCard] = []
        seen: set[tuple] = set()

        for record in records:
            if record.crop is None:
                continue
            key = (record.crop.slug, record.district, record.state, record.mandi_name, record.variety, record.unit)
            if key in seen:
                continue
            seen.add(key)

            previous = await db.scalar(
                select(MandiPrice.price_modal)
                .where(*_same_series(record), MandiPrice.price_date < record.price_date)
                .order_by(desc(MandiPrice.price_date))
                .limit(1)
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
                    mandi_name=record.mandi_name,
                    unit=record.unit,
                    source=record.source,
                )
            )
            if len(cards) >= limit:
                break
        return cards

    async def nearby_markets(
        self,
        db: AsyncSession,
        *,
        latitude: float,
        longitude: float,
        radius_km: float,
        crop_id: uuid.UUID | None,
        limit: int,
    ) -> list[MandiNearbyMarket]:
        """Straight-line distance to markets that have a sourced coordinate."""

        origin = cast(func.ST_SetSRID(func.ST_MakePoint(longitude, latitude), 4326), Geography(srid=4326))
        point = cast(MandiMarket.location, Geography(srid=4326))
        distance = func.ST_Distance(point, origin)
        query = select(MandiMarket, distance).where(func.ST_DWithin(point, origin, radius_km * 1000))
        if get_settings().APP_ENV == "production":
            query = query.where(MandiMarket.source != DEMO_SOURCE)
        if crop_id is not None:
            query = query.where(
                select(MandiPrice.id)
                .where(MandiPrice.market_id == MandiMarket.id, MandiPrice.crop_id == crop_id)
                .exists()
            )
        rows = (await db.execute(query.order_by(distance, MandiMarket.id).limit(limit))).all()
        results = []
        for market, metres in rows:
            prices = select(MandiPrice).options(selectinload(MandiPrice.crop)).where(
                MandiPrice.market_id == market.id
            )
            if crop_id is not None:
                prices = prices.where(MandiPrice.crop_id == crop_id)
            latest = (
                await db.execute(prices.order_by(desc(MandiPrice.price_date), MandiPrice.id).limit(5))
            ).scalars().all()
            shape = to_shape(market.location)
            results.append(
                MandiNearbyMarket(
                    id=market.id,
                    name=market.name,
                    state=market.state,
                    district=market.district,
                    latitude=shape.y,
                    longitude=shape.x,
                    location_source=market.location_source,
                    distance_km=round(metres / 1000, 1),
                    latest_prices=[MandiPriceRead.model_validate(item) for item in latest],
                )
            )
        return results

    async def source_status(self, db: AsyncSession) -> list[MandiSourceStatus]:
        ranked = (
            select(
                MandiImportRun.id,
                func.row_number()
                .over(partition_by=MandiImportRun.source, order_by=MandiImportRun.created_at.desc())
                .label("position"),
            )
            .where(MandiImportRun.finished_at.is_not(None))
            .subquery()
        )
        runs = (
            await db.execute(
                select(MandiImportRun).join(ranked, ranked.c.id == MandiImportRun.id)
                .where(ranked.c.position == 1).order_by(MandiImportRun.source)
            )
        ).scalars().all()
        cutoff = date.today() - timedelta(days=STALE_AFTER_DAYS)
        return [
            MandiSourceStatus(
                source=run.source,
                licence=run.licence,
                reference=run.reference,
                last_imported_at=run.finished_at,
                latest_observation=run.latest_observation,
                rejected_count=run.rejected_count,
                is_stale=run.latest_observation is None or run.latest_observation < cutoff,
            )
            for run in runs
        ]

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
