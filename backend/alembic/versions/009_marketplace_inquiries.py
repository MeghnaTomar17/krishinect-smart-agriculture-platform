"""Add inquiries, favorites, coarse public listing location and moderation flags."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geometry
from sqlalchemy.dialects import postgresql

revision: str = "009_marketplace_inquiries"
down_revision: Union[str, None] = "008_prediction_records"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _uuid(name: str, nullable: bool = False) -> sa.Column:
    return sa.Column(name, postgresql.UUID(as_uuid=True), nullable=nullable)


def _stamp(name: str) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


def upgrade() -> None:
    op.add_column(
        "crop_listings",
        sa.Column("public_point", Geometry(geometry_type="POINT", srid=4326, spatial_index=False), nullable=True),
    )
    op.add_column("crop_listings", sa.Column("public_locality", sa.String(255), nullable=True))
    op.add_column("crop_listings", sa.Column("hidden_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("crop_listings", sa.Column("hidden_reason", sa.String(500), nullable=True))
    # Matches the geography expression used by radius search.
    op.execute(
        "CREATE INDEX ix_crop_listings_public_point_geography ON crop_listings "
        "USING gist ((public_point::geography))"
    )

    op.create_table(
        "purchase_inquiries",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        _uuid("listing_id"),
        _uuid("buyer_id"),
        sa.Column("idempotency_key", sa.String(64), nullable=False),
        sa.Column("quantity", sa.Numeric(12, 2), nullable=False),
        sa.Column("unit", sa.String(32), nullable=False),
        sa.Column("proposed_price", sa.Numeric(12, 2), nullable=True),
        sa.Column("asking_price", sa.Numeric(12, 2), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("pickup_timeframe", sa.String(128), nullable=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("farmer_response", sa.Text(), nullable=True),
        sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
        _stamp("created_at"),
        _stamp("updated_at"),
        sa.ForeignKeyConstraint(["listing_id"], ["crop_listings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["buyer_id"], ["buyers.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("buyer_id", "idempotency_key", name="uq_purchase_inquiries_buyer_key"),
        sa.CheckConstraint(
            "status IN ('pending', 'responded', 'declined', 'withdrawn', 'closed')",
            name="ck_purchase_inquiries_status",
        ),
        sa.CheckConstraint("quantity > 0", name="ck_purchase_inquiries_quantity"),
        sa.CheckConstraint("proposed_price IS NULL OR proposed_price > 0", name="ck_purchase_inquiries_price"),
    )
    op.create_index("ix_purchase_inquiries_listing_id", "purchase_inquiries", ["listing_id"])
    op.create_index("ix_purchase_inquiries_buyer_created", "purchase_inquiries", ["buyer_id", "created_at"])

    op.create_table(
        "favorites",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        _uuid("buyer_id"),
        _uuid("listing_id"),
        _stamp("created_at"),
        sa.ForeignKeyConstraint(["buyer_id"], ["buyers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["listing_id"], ["crop_listings.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("buyer_id", "listing_id", name="uq_favorites_buyer_listing"),
    )


def downgrade() -> None:
    """Destructive: inquiries, favorites and public locations are lost."""

    op.drop_table("favorites")
    op.drop_table("purchase_inquiries")
    op.execute("DROP INDEX IF EXISTS ix_crop_listings_public_point_geography")
    for column in ("hidden_reason", "hidden_at", "public_locality", "public_point"):
        op.drop_column("crop_listings", column)
