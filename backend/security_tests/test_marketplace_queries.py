"""Database-independent checks for public marketplace query visibility and filters."""

from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

from sqlalchemy.dialects import postgresql

from app.schemas.crop import ListingSortField, SortOrder
from app.services.crop_service import CropService
from security_tests.async_helpers import run_immediate


def test_browse_query_limits_public_feed_to_active_with_location_and_ranges() -> None:
    count_result = MagicMock()
    count_result.scalar_one.return_value = 0
    page_result = MagicMock()
    page_result.scalars.return_value.unique.return_value.all.return_value = []
    db = MagicMock()
    db.execute = AsyncMock(side_effect=[count_result, page_result])

    run_immediate(
        CropService().browse_listings(
            db,
            page=1,
            page_size=12,
            search="wheat",
            category_id=None,
            state="Maharashtra",
            district="Pune",
            min_price=Decimal("10"),
            max_price=Decimal("100"),
            min_quantity=Decimal("2"),
            max_quantity=Decimal("20"),
            unit=" KG ",
            sort_by=ListingSortField.PRICE,
            sort_order=SortOrder.ASC,
        )
    )

    assert db.execute.await_count == 2
    page_sql = str(
        db.execute.await_args_list[1].args[0].compile(
            dialect=postgresql.dialect(),
            compile_kwargs={"literal_binds": True},
        )
    )
    assert "crop_listings.status = 'active'" in page_sql
    assert "farmers.state ILIKE" in page_sql
    assert "farmers.district ILIKE" in page_sql
    assert "crop_listings.quantity >=" in page_sql
    assert "crop_listings.quantity <=" in page_sql
    assert "crop_listings.id ASC" in page_sql
    assert "lower(trim(crop_listings.unit)) = 'kg'" in page_sql
