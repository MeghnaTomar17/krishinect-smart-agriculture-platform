"""Efficient analytics aggregations over existing marketplace and farm data."""

from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ListingStatus
from app.models.crop_listing import CropListing
from app.models.farm_location import FarmLocation
from app.models.farmer import Farmer
from app.models.user import User
from app.schemas.analytics import FarmerAnalyticsRead, ListingActivityPoint, PriceByUnit, QuantityByUnit


class AnalyticsService:
    async def farmer_summary(
        self, db: AsyncSession, user: User, from_date: date, to_date: date
    ) -> FarmerAnalyticsRead:
        farmer_result = await db.execute(select(Farmer.id).where(Farmer.user_id == user.id))
        farmer_id = farmer_result.scalar_one_or_none()
        if farmer_id is None:
            from fastapi import HTTPException
            raise HTTPException(status_code=403, detail="Farmer profile required")

        start = datetime.combine(from_date, time.min, tzinfo=timezone.utc)
        end = datetime.combine(to_date + timedelta(days=1), time.min, tzinfo=timezone.utc)
        activity_result = await db.execute(
            select(func.date(CropListing.created_at).label("day"), func.count(CropListing.id))
            .where(CropListing.farmer_id == farmer_id, CropListing.created_at >= start, CropListing.created_at < end)
            .group_by(func.date(CropListing.created_at)).order_by(func.date(CropListing.created_at))
        )
        status_result = await db.execute(
            select(CropListing.status, func.count(CropListing.id))
            .where(CropListing.farmer_id == farmer_id).group_by(CropListing.status)
        )
        quantity_result = await db.execute(
            select(CropListing.unit, func.sum(CropListing.quantity))
            .where(CropListing.farmer_id == farmer_id, CropListing.status == ListingStatus.ACTIVE)
            .group_by(CropListing.unit).order_by(CropListing.unit)
        )
        price_result = await db.execute(
            select(CropListing.unit, func.avg(CropListing.price_per_unit), func.count(CropListing.id))
            .where(CropListing.farmer_id == farmer_id, CropListing.status == ListingStatus.ACTIVE)
            .group_by(CropListing.unit).order_by(CropListing.unit)
        )
        farms_result = await db.execute(
            select(func.count(FarmLocation.id), func.coalesce(func.sum(FarmLocation.area_hectares), 0.0))
            .where(FarmLocation.farmer_id == farmer_id, FarmLocation.archived_at.is_(None))
        )
        farm_count, farm_area = farms_result.one()
        activity_by_day = {row[0]: row[1] for row in activity_result.all()}
        activity_points = [
            ListingActivityPoint(date=from_date + timedelta(days=offset), count=activity_by_day.get(from_date + timedelta(days=offset), 0))
            for offset in range((to_date - from_date).days + 1)
        ]
        return FarmerAnalyticsRead(
            from_date=from_date,
            to_date=to_date,
            listings_created=activity_points,
            current_status_counts={str(status.value if hasattr(status, "value") else status): count for status, count in status_result.all()},
            available_quantity_by_unit=[QuantityByUnit(unit=unit, quantity=quantity or 0) for unit, quantity in quantity_result.all()],
            average_listing_price_by_unit=[PriceByUnit(unit=unit, average_price_per_unit=average, listing_count=count) for unit, average, count in price_result.all()],
            farm_count=farm_count,
            farm_area_hectares=float(farm_area or 0),
        )


analytics_service = AnalyticsService()
