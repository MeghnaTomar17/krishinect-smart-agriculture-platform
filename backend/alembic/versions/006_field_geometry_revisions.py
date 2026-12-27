"""Keep every saved field boundary."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geometry
from sqlalchemy.dialects import postgresql

revision: str = "006_field_geometry_revisions"
down_revision: Union[str, None] = "005_farms_and_field_columns"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "field_geometry_revisions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("field_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("geometry", Geometry(geometry_type="GEOMETRY", srid=4326, spatial_index=False), nullable=False),
        sa.Column("area_sq_m", sa.Float(), nullable=True),
        sa.Column("created_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["field_id"], ["farm_locations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.UniqueConstraint("field_id", "revision", name="uq_field_geometry_revisions_field_revision"),
    )
    # One revision per existing field, copied from its current boundary.
    op.execute(
        """
        INSERT INTO field_geometry_revisions
            (id, field_id, revision, geometry, area_sq_m, created_by_user_id, created_at)
        SELECT gen_random_uuid(), f.id, f.revision, f.geometry, f.area_sq_m, o.user_id, f.created_at
        FROM farm_locations AS f JOIN farmers AS o ON o.id = f.farmer_id
        """
    )


def downgrade() -> None:
    """Destructive: former boundaries are lost."""

    op.drop_table("field_geometry_revisions")
