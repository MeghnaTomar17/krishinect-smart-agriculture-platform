"""Add farms and additive field columns to farm_locations."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geometry
from sqlalchemy.dialects import postgresql

revision: str = "005_farms_and_field_columns"
down_revision: Union[str, None] = "004_auth_lifecycle"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "farms",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("farmer_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("locality", sa.String(length=255), nullable=True),
        sa.Column("location", Geometry(geometry_type="POINT", srid=4326, spatial_index=False), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["farmer_id"], ["farmers.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("id", "farmer_id", name="uq_farms_id_farmer"),
    )
    op.create_index("ix_farms_farmer_id", "farms", ["farmer_id"])

    op.add_column("farm_locations", sa.Column("farm_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("farm_locations", sa.Column("area_sq_m", sa.Float(), nullable=True))
    op.add_column("farm_locations", sa.Column("revision", sa.Integer(), server_default="1", nullable=False))
    op.add_column("farm_locations", sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("farm_locations", sa.Column("notes", sa.Text(), nullable=True))
    op.add_column("farm_locations", sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True))

    op.execute("UPDATE farm_locations SET updated_at = created_at")
    # Stored area_hectares values are left exactly as they were.
    op.execute(
        "UPDATE farm_locations SET area_sq_m = ST_Area(geometry::geography) "
        "WHERE ST_GeometryType(geometry) <> 'ST_Point'"
    )
    op.alter_column("farm_locations", "updated_at", nullable=False, server_default=sa.func.now())

    op.create_check_constraint(
        "ck_farm_locations_area_sq_m_nonnegative", "farm_locations", "area_sq_m IS NULL OR area_sq_m >= 0"
    )
    op.create_foreign_key(
        "fk_farm_locations_farm_owner", "farm_locations", "farms", ["farm_id", "farmer_id"], ["id", "farmer_id"]
    )
    op.create_index("ix_farm_locations_farm_id", "farm_locations", ["farm_id"])
    op.create_index(
        "ix_farm_locations_active_farmer",
        "farm_locations",
        ["farmer_id"],
        postgresql_where=sa.text("archived_at IS NULL"),
    )


def downgrade() -> None:
    """Destructive: archived fields become visible again and farm grouping is lost."""

    op.drop_index("ix_farm_locations_active_farmer", table_name="farm_locations")
    op.drop_index("ix_farm_locations_farm_id", table_name="farm_locations")
    op.drop_constraint("fk_farm_locations_farm_owner", "farm_locations", type_="foreignkey")
    op.drop_constraint("ck_farm_locations_area_sq_m_nonnegative", "farm_locations", type_="check")
    for column in ("updated_at", "notes", "archived_at", "revision", "area_sq_m", "farm_id"):
        op.drop_column("farm_locations", column)
    op.drop_index("ix_farms_farmer_id", table_name="farms")
    op.drop_table("farms")
