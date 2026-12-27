"""Explicit reference/demo data seeding for development and tests."""

import argparse
import asyncio
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.database.session import get_session_maker
from app.models.crop_category import CropCategory
from app.models.mandi_price import MandiPrice

DEMO_SOURCE = "demo-seed"

DEFAULT_CATEGORIES = [
    {"name": "Wheat", "slug": "wheat"},
    {"name": "Rice", "slug": "rice"},
    {"name": "Tomato", "slug": "tomato"},
    {"name": "Onion", "slug": "onion"},
    {"name": "Potato", "slug": "potato"},
    {"name": "Cotton", "slug": "cotton"},
]


async def seed_categories(db: AsyncSession) -> list[CropCategory]:
    result = await db.execute(select(CropCategory))
    existing = {category.slug: category for category in result.scalars().all()}
    missing = [item for item in DEFAULT_CATEGORIES if item["slug"] not in existing]
    if missing:
        db.add_all([CropCategory(**item) for item in missing])
        await db.commit()
        result = await db.execute(select(CropCategory))
        existing = {category.slug: category for category in result.scalars().all()}
    return sorted(existing.values(), key=lambda category: category.name)


async def seed_mandi_prices(db: AsyncSession) -> None:
    result = await db.execute(select(MandiPrice.id).limit(1))
    if result.scalar_one_or_none() is not None:
        return

    categories = await seed_categories(db)
    slug_map = {category.slug: category for category in categories}
    today = date.today()
    records = [
        MandiPrice(
            crop_id=slug_map["wheat"].id,
            state="Maharashtra",
            district="Pune",
            mandi_name="Pune APMC",
            price_min=Decimal("2100"),
            price_max=Decimal("2300"),
            price_modal=Decimal("2200"),
            price_date=today,
        ),
        MandiPrice(
            crop_id=slug_map["wheat"].id,
            state="Maharashtra",
            district="Pune",
            mandi_name="Pune APMC",
            price_min=Decimal("2050"),
            price_max=Decimal("2250"),
            price_modal=Decimal("2150"),
            price_date=today - timedelta(days=1),
        ),
        MandiPrice(
            crop_id=slug_map["rice"].id,
            state="Maharashtra",
            district="Nashik",
            mandi_name="Nashik APMC",
            price_min=Decimal("3200"),
            price_max=Decimal("3500"),
            price_modal=Decimal("3350"),
            price_date=today,
        ),
        MandiPrice(
            crop_id=slug_map["tomato"].id,
            state="Karnataka",
            district="Bengaluru Urban",
            mandi_name="Yeshwanthpur APMC",
            price_min=Decimal("18"),
            price_max=Decimal("28"),
            price_modal=Decimal("22"),
            price_date=today,
        ),
        MandiPrice(
            crop_id=slug_map["onion"].id,
            state="Karnataka",
            district="Bengaluru Urban",
            mandi_name="Yeshwanthpur APMC",
            price_min=Decimal("25"),
            price_max=Decimal("35"),
            price_modal=Decimal("30"),
            price_date=today - timedelta(days=2),
        ),
    ]
    for record in records:
        # Marked so production queries never present demonstration prices.
        record.source = DEMO_SOURCE
        record.unit = "kg" if record.price_modal < 100 else "quintal"
    db.add_all(records)
    await db.commit()


async def _run_seed_command(*, include_categories: bool, include_demo_mandi: bool) -> None:
    settings = get_settings()
    if include_demo_mandi and (
        settings.APP_ENV != "development" or "APP_ENV" not in settings.model_fields_set
    ):
        raise RuntimeError(
            "Set APP_ENV=development explicitly before seeding demonstration mandi prices"
        )

    async with get_session_maker()() as session:
        if include_categories or include_demo_mandi:
            await seed_categories(session)
        if include_demo_mandi:
            await seed_mandi_prices(session)


def main() -> None:
    parser = argparse.ArgumentParser(description="Explicit KrishiNect reference/demo data seeding")
    parser.add_argument("--categories", action="store_true", help="insert missing default categories")
    parser.add_argument(
        "--demo-mandi",
        action="store_true",
        help="insert development-only demonstration mandi prices",
    )
    args = parser.parse_args()
    if not args.categories and not args.demo_mandi:
        parser.error("choose --categories or --demo-mandi")
    try:
        asyncio.run(
            _run_seed_command(
                include_categories=args.categories,
                include_demo_mandi=args.demo_mandi,
            )
        )
    except RuntimeError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
