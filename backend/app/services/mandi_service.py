"""Mandi price query service."""

import uuid
from datetime import date, timedelta
from decimal import Decimal

from geoalchemy2 import Geography
from geoalchemy2.shape import to_shape
from sqlalchemy import case, cast, desc, func, select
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
from app.services.mandi_daily_sync import sync_status


STALE_AFTER_DAYS = 7


def _public_rows() -> list:
    """Only traceable, completed imports qualify as production price observations."""

    if get_settings().APP_ENV != "production":
        return []
    return [
        MandiPrice.source.is_not(None),
        func.trim(MandiPrice.source) != "",
        MandiPrice.source != DEMO_SOURCE,
        MandiPrice.market_id.is_not(None),
        MandiPrice.unit.is_not(None),
        func.trim(MandiPrice.unit) != "",
        select(MandiImportRun.id).where(
            MandiImportRun.id == MandiPrice.import_run_id,
            MandiImportRun.source == MandiPrice.source,
            MandiImportRun.finished_at.is_not(None),
        ).correlate(MandiPrice).exists(),
        select(MandiMarket.id).where(
            MandiMarket.id == MandiPrice.market_id,
            MandiMarket.source == MandiPrice.source,
        ).correlate(MandiPrice).exists(),
    ]


def _series_key(record: MandiPrice) -> tuple:
    market = record.market_id or (record.state, record.district, record.mandi_name)
    return (record.crop_id, market, record.variety, record.unit, record.source)


def _same_series(record: MandiPrice) -> list:
    return [
        MandiPrice.crop_id == record.crop_id,
        MandiPrice.market_id.is_not_distinct_from(record.market_id),
        *([] if record.market_id is not None else [
            MandiPrice.state == record.state,
            MandiPrice.district.is_not_distinct_from(record.district),
            MandiPrice.mandi_name.is_not_distinct_from(record.mandi_name),
        ]),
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
            select(MandiPrice.state).where(*_public_rows()).distinct().order_by(MandiPrice.state.asc())
        )
        districts_result = await db.execute(
            select(MandiPrice.district)
            .where(MandiPrice.district.is_not(None), *_public_rows())
            .distinct()
            .order_by(MandiPrice.district.asc())
        )
        crops_result = await db.execute(select(CropCategory).where(select(MandiPrice.id).where(MandiPrice.crop_id == CropCategory.id, *_public_rows()).exists()).order_by(CropCategory.name.asc()))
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
            func.lower(MandiPrice.state) == state.strip().lower(),
            MandiPrice.price_date >= start_date,
            *_public_rows(),
        ]
        if district:
            filters.append(func.lower(MandiPrice.district) == district.strip().lower())
        if market_id:
            filters.append(MandiPrice.market_id == market_id)
        if unit:
            filters.append(MandiPrice.unit == unit)

        records = (
            await db.execute(select(MandiPrice).where(*filters).order_by(MandiPrice.price_date.asc(), MandiPrice.id.asc()))
        ).scalars().all()

        # A trend never mixes markets, varieties or units: use the most recently observed series.
        series = None
        series_count = len({_series_key(record) for record in records})
        if records:
            latest = _series_key(records[-1])
            # Legacy schemas may contain duplicate dates; retain the stable latest UUID.
            by_date = {record.price_date: record for record in records if _series_key(record) == latest}
            records = list(by_date.values())
            newest = records[-1]
            series = MandiSeries(
                market_id=newest.market_id,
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
        # Rank within the same exact identity before limiting the number of cards.
        # Older unlinked rows use their location text only in non-production contexts.
        series_columns = (
            MandiPrice.crop_id, MandiPrice.market_id, MandiPrice.variety, MandiPrice.unit, MandiPrice.source,
            *[case((MandiPrice.market_id.is_(None), column)) for column in
              (MandiPrice.state, MandiPrice.district, MandiPrice.mandi_name)],
        )
        ranked = select(
            MandiPrice.id,
            func.row_number().over(
                partition_by=series_columns,
                order_by=(MandiPrice.price_date.desc(), MandiPrice.id.desc()),
            ).label("position"),
        ).where(*_public_rows())
        if state:
            ranked = ranked.where(func.lower(MandiPrice.state) == state.strip().lower())
        ranked = ranked.subquery()
        query = (
            select(MandiPrice).join(ranked, MandiPrice.id == ranked.c.id)
            .options(selectinload(MandiPrice.crop)).where(ranked.c.position == 1)
            .order_by(MandiPrice.price_date.desc(), MandiPrice.id.desc()).limit(limit)
        )
        records = (await db.execute(query)).scalars().unique().all()
        cards: list[MandiDashboardCard] = []

        for record in records:
            if record.crop is None:
                continue

            previous = await db.scalar(
                select(MandiPrice.price_modal)
                .where(*_same_series(record), *_public_rows(), MandiPrice.price_date < record.price_date)
                .order_by(desc(MandiPrice.price_date), MandiPrice.id.desc())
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
                    market_id=record.market_id,
                    variety=record.variety or None,
                    import_run_id=record.import_run_id,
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
        if crop_id is not None or get_settings().APP_ENV == "production":
            query = query.where(
                select(MandiPrice.id)
                .where(MandiPrice.market_id == MandiMarket.id, *_public_rows(),
                       *([MandiPrice.crop_id == crop_id] if crop_id is not None else []))
                .exists()
            )
        rows = (await db.execute(query.order_by(distance, MandiMarket.id).limit(limit))).all()
        results = []
        for market, metres in rows:
            prices = select(MandiPrice).options(selectinload(MandiPrice.crop)).where(
                MandiPrice.market_id == market.id, *_public_rows()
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
                .over(partition_by=MandiImportRun.source, order_by=(MandiImportRun.created_at.desc(), MandiImportRun.id.desc()))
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
        successful = (await db.execute(
            select(MandiImportRun.source, func.max(MandiImportRun.finished_at), func.max(MandiImportRun.latest_observation))
            .where(MandiImportRun.finished_at.is_not(None), MandiImportRun.latest_observation.is_not(None))
            .group_by(MandiImportRun.source)
        )).all()
        progress = {source: (finished, latest) for source, finished, latest in successful}
        synchronization = await sync_status(db)
        cutoff = date.today() - timedelta(days=STALE_AFTER_DAYS)
        return [
            MandiSourceStatus(
                source=run.source,
                licence=run.licence,
                reference=run.reference,
                last_imported_at=run.finished_at,
                last_successful_import_at=progress.get(run.source, (None, None))[0],
                latest_observation=progress.get(run.source, (None, None))[1],
                rejected_count=run.rejected_count,
                is_stale=progress.get(run.source, (None, None))[1] is None or progress[run.source][1] < cutoff,
                synchronization=synchronization if run.source == "agmarknet-ogd" else None,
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
            filters.append(func.lower(MandiPrice.state) == state.strip().lower())
        if district:
            filters.append(func.lower(MandiPrice.district) == district.strip().lower())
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
