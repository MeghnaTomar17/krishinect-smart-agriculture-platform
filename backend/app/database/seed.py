"""Reference data seeding for development and tests."""

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.crop_category import CropCategory
from app.models.mandi_price import MandiPrice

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
    existing = list(result.scalars().all())
    if existing:
        return existing

    categories = [CropCategory(**item) for item in DEFAULT_CATEGORIES]
    db.add_all(categories)
    await db.commit()
    for category in categories:
        await db.refresh(category)
    return categories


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
    db.add_all(records)
    await db.commit()
