"""Add mandi markets, import runs and price provenance."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geometry
from sqlalchemy.dialects import postgresql

revision: str = "010_mandi_provenance"
down_revision: Union[str, None] = "009_marketplace_inquiries"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _id() -> sa.Column:
    return sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False)


def _created() -> sa.Column:
    return sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


def upgrade() -> None:
    op.create_table(
        "mandi_markets",
        _id(),
        sa.Column("source", sa.String(64), nullable=False),
        sa.Column("source_market_key", sa.String(128), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("state", sa.String(128), nullable=False),
        sa.Column("district", sa.String(128), nullable=True),
        sa.Column("location", Geometry(geometry_type="POINT", srid=4326, spatial_index=False), nullable=True),
        sa.Column("location_source", sa.String(255), nullable=True),
        _created(),
        sa.UniqueConstraint("source", "source_market_key", name="uq_mandi_markets_source_key"),
    )
    op.execute(
        "CREATE INDEX ix_mandi_markets_location_geography ON mandi_markets USING gist ((location::geography))"
    )

    op.create_table(
        "mandi_import_runs",
        _id(),
        sa.Column("source", sa.String(64), nullable=False),
        sa.Column("licence", sa.String(255), nullable=False),
        sa.Column("reference", sa.String(512), nullable=True),
        sa.Column("checksum_sha256", sa.String(64), nullable=False),
        sa.Column("inserted_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("updated_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("unchanged_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("rejected_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("rejections", postgresql.JSONB(), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("latest_observation", sa.Date(), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        _created(),
    )
    op.create_index("ix_mandi_import_runs_source", "mandi_import_runs", ["source"])

    op.add_column("mandi_prices", sa.Column("market_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("mandi_prices", sa.Column("variety", sa.String(128), server_default="", nullable=False))
    op.add_column("mandi_prices", sa.Column("unit", sa.String(32), nullable=True))
    op.add_column("mandi_prices", sa.Column("source", sa.String(64), nullable=True))
    op.add_column("mandi_prices", sa.Column("import_run_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.create_foreign_key("fk_mandi_prices_market", "mandi_prices", "mandi_markets", ["market_id"], ["id"])
    op.create_foreign_key(
        "fk_mandi_prices_import_run", "mandi_prices", "mandi_import_runs", ["import_run_id"], ["id"]
    )
    # One observation per series and date. Rows recorded before provenance are left alone.
    op.create_index(
        "uq_mandi_prices_series_date",
        "mandi_prices",
        ["source", "market_id", "crop_id", "variety", "unit", "price_date"],
        unique=True,
        postgresql_where=sa.text("source IS NOT NULL AND market_id IS NOT NULL"),
    )


def downgrade() -> None:
    """Destructive: provenance, markets and import history are lost. Prices remain."""

    op.drop_index("uq_mandi_prices_series_date", table_name="mandi_prices")
    op.drop_constraint("fk_mandi_prices_import_run", "mandi_prices", type_="foreignkey")
    op.drop_constraint("fk_mandi_prices_market", "mandi_prices", type_="foreignkey")
    for column in ("import_run_id", "source", "unit", "variety", "market_id"):
        op.drop_column("mandi_prices", column)
    op.drop_table("mandi_import_runs")
    op.execute("DROP INDEX IF EXISTS ix_mandi_markets_location_geography")
    op.drop_table("mandi_markets")
