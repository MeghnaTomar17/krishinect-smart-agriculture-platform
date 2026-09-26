"""Add listing image_url and mandi district columns."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "002_marketplace_mandi"
down_revision: Union[str, None] = "001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("crop_listings", sa.Column("image_url", sa.String(length=512), nullable=True))
    op.add_column("mandi_prices", sa.Column("district", sa.String(length=128), nullable=True))
    op.create_index("ix_mandi_prices_district", "mandi_prices", ["district"], unique=False)
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_crop_listings_title_search "
        "ON crop_listings USING gin (to_tsvector('english', coalesce(title, '') || ' ' || coalesce(description, '')))"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_crop_listings_title_search")
    op.drop_index("ix_mandi_prices_district", table_name="mandi_prices")
    op.drop_column("mandi_prices", "district")
    op.drop_column("crop_listings", "image_url")
