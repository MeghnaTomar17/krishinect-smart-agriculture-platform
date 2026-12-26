"""Align native enum ORM types and enforce core price/quantity invariants."""

from typing import Sequence, Union

from alembic import op

revision: str = "003_domain_integrity_constraints"
down_revision: Union[str, None] = "002_marketplace_mandi"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # PostgreSQL validates existing rows when adding these constraints. If any
    # violate the invariant, this revision fails transactionally without changing
    # or rewriting those rows; review/correct the data before retrying.
    op.create_check_constraint(
        "ck_crop_listings_price_positive",
        "crop_listings",
        "price_per_unit > 0",
    )
    op.create_check_constraint(
        "ck_crop_listings_quantity_positive",
        "crop_listings",
        "quantity > 0",
    )
    op.create_check_constraint(
        "ck_mandi_prices_valid_price_range",
        "mandi_prices",
        "price_min >= 0 AND price_min <= price_modal AND price_modal <= price_max",
    )


def downgrade() -> None:
    op.drop_constraint("ck_mandi_prices_valid_price_range", "mandi_prices", type_="check")
    op.drop_constraint("ck_crop_listings_quantity_positive", "crop_listings", type_="check")
    op.drop_constraint("ck_crop_listings_price_positive", "crop_listings", type_="check")
