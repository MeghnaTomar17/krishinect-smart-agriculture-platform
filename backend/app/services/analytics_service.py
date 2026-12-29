"""Efficient analytics aggregations over existing marketplace and farm data."""

from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ListingStatus
from app.models.crop_listing import CropListing
from app.models.farm_location import FarmLocation
from app.models.buyer import Buyer
from app.models.farmer import Farmer
from app.models.field_history import FieldCropCycle, FieldSoilObservation
from app.models.message import Message
from app.models.prediction_record import PredictionRecord
from app.models.purchase_inquiry import Favorite, PurchaseInquiry
from app.models.user import User
from app.schemas.analytics import BuyerAnalyticsRead, FarmerAnalyticsRead, ListingActivityPoint, PriceByUnit, QuantityByUnit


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
        unit = func.lower(func.trim(CropListing.unit))
        quantity_result = await db.execute(
            select(unit, func.sum(CropListing.quantity))
            .where(CropListing.farmer_id == farmer_id, CropListing.status == ListingStatus.ACTIVE)
            .group_by(unit).order_by(unit)
        )
        price_result = await db.execute(
            select(unit, func.avg(CropListing.price_per_unit), func.count(CropListing.id))
            .where(CropListing.farmer_id == farmer_id, CropListing.status == ListingStatus.ACTIVE)
            .group_by(unit).order_by(unit)
        )
        farms_result = await db.execute(
            select(func.count(FarmLocation.id), func.coalesce(func.sum(func.coalesce(FarmLocation.area_sq_m / 10_000, FarmLocation.area_hectares)), 0.0))
            .where(FarmLocation.farmer_id == farmer_id, FarmLocation.archived_at.is_(None))
        )
        farm_count, farm_area = farms_result.one()
        # Field history counts cover active fields; predictions and inquiries use the date range.
        owned_active = (FarmLocation.farmer_id == farmer_id, FarmLocation.archived_at.is_(None))
        cycle_counts = await db.execute(
            select(FieldCropCycle.status, func.count(FieldCropCycle.id))
            .join(FarmLocation, FarmLocation.id == FieldCropCycle.field_id)
            .where(*owned_active).group_by(FieldCropCycle.status)
        )
        soil_count = await db.scalar(
            select(func.count(FieldSoilObservation.id))
            .join(FarmLocation, FarmLocation.id == FieldSoilObservation.field_id)
            .where(*owned_active, FieldSoilObservation.voided_at.is_(None))
        )
        prediction_counts = await db.execute(
            select(PredictionRecord.module_id, func.count(PredictionRecord.id))
            .where(PredictionRecord.farmer_id == farmer_id,
                   PredictionRecord.created_at >= start, PredictionRecord.created_at < end)
            .group_by(PredictionRecord.module_id)
        )
        inquiry_counts = await db.execute(
            select(PurchaseInquiry.status, func.count(PurchaseInquiry.id))
            .join(CropListing, CropListing.id == PurchaseInquiry.listing_id)
            .where(CropListing.farmer_id == farmer_id,
                   PurchaseInquiry.created_at >= start, PurchaseInquiry.created_at < end)
            .group_by(PurchaseInquiry.status)
        )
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
            crop_cycles_by_status=dict(cycle_counts.all()),
            predictions_by_module=dict(prediction_counts.all()),
            inquiries_by_status=dict(inquiry_counts.all()),
            soil_observations=soil_count or 0,
        )

    async def buyer_summary(self, db: AsyncSession, user: User) -> BuyerAnalyticsRead:
        buyer_id = await db.scalar(select(Buyer.id).where(Buyer.user_id == user.id))
        if buyer_id is None:
            from fastapi import HTTPException
            raise HTTPException(status_code=403, detail="Buyer profile required")
        inquiries = await db.execute(
            select(PurchaseInquiry.status, func.count(PurchaseInquiry.id))
            .where(PurchaseInquiry.buyer_id == buyer_id).group_by(PurchaseInquiry.status)
        )
        other = case((Message.sender_id == user.id, Message.recipient_id), else_=Message.sender_id)
        conversations = await db.scalar(
            select(func.count(func.distinct(other)))
            .where((Message.sender_id == user.id) | (Message.recipient_id == user.id))
        )
        return BuyerAnalyticsRead(
            inquiries_by_status=dict(inquiries.all()),
            favorite_count=await db.scalar(select(func.count(Favorite.id)).join(CropListing, CropListing.id == Favorite.listing_id)
                                           .where(Favorite.buyer_id == buyer_id, CropListing.status == ListingStatus.ACTIVE,
                                                  CropListing.hidden_at.is_(None))) or 0,
            conversation_count=conversations or 0,
        )


analytics_service = AnalyticsService()
