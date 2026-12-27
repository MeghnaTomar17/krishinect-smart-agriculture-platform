"""Add crop cycles, soil observations and field activities."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "007_field_history"
down_revision: Union[str, None] = "006_field_geometry_revisions"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _uuid(name: str, nullable: bool = False) -> sa.Column:
    return sa.Column(name, postgresql.UUID(as_uuid=True), nullable=nullable)


def _id() -> sa.Column:
    return sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False)


def _stamp(name: str) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


def _field_fk() -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(["field_id"], ["farm_locations.id"], ondelete="CASCADE")


def _cycle_fk(name: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        ["crop_cycle_id", "field_id"], ["field_crop_cycles.id", "field_crop_cycles.field_id"], name=name
    )


def _author_fk() -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL")


def upgrade() -> None:
    op.create_table(
        "field_crop_cycles",
        _id(),
        _uuid("field_id"),
        sa.Column("crop_name", sa.String(128), nullable=False),
        _uuid("crop_category_id", nullable=True),
        sa.Column("variety_name", sa.String(128), nullable=True),
        sa.Column("season_label", sa.String(64), nullable=True),
        sa.Column("sowing_date", sa.Date(), nullable=True),
        sa.Column("expected_harvest_date", sa.Date(), nullable=True),
        sa.Column("actual_harvest_date", sa.Date(), nullable=True),
        sa.Column("harvest_quantity", sa.Float(), nullable=True),
        sa.Column("harvest_unit", sa.String(16), nullable=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        _stamp("created_at"),
        _stamp("updated_at"),
        _field_fk(),
        sa.ForeignKeyConstraint(["crop_category_id"], ["crop_categories.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("id", "field_id", name="uq_field_crop_cycles_id_field"),
        sa.CheckConstraint("status IN ('planned', 'active', 'harvested', 'closed')", name="ck_field_crop_cycles_status"),
        sa.CheckConstraint(
            "(harvest_quantity IS NULL) = (harvest_unit IS NULL)", name="ck_field_crop_cycles_harvest_pair"
        ),
    )
    op.create_index("ix_field_crop_cycles_field_id", "field_crop_cycles", ["field_id"])

    op.create_table(
        "field_soil_observations",
        _id(),
        _uuid("field_id"),
        _uuid("crop_cycle_id", nullable=True),
        sa.Column("observed_on", sa.Date(), nullable=False),
        sa.Column("source", sa.String(32), nullable=False),
        sa.Column("ph", sa.Float(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        _uuid("created_by_user_id", nullable=True),
        _stamp("created_at"),
        sa.Column("voided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("void_reason", sa.String(500), nullable=True),
        _field_fk(),
        _cycle_fk("fk_field_soil_observations_cycle"),
        _author_fk(),
        sa.CheckConstraint(
            "source IN ('lab_report', 'soil_health_card', 'test_kit', 'other')",
            name="ck_field_soil_observations_source",
        ),
        sa.CheckConstraint("ph IS NULL OR (ph >= 0 AND ph <= 14)", name="ck_field_soil_observations_ph"),
    )
    op.create_index("ix_field_soil_observations_field_id", "field_soil_observations", ["field_id"])

    op.create_table(
        "field_soil_measurements",
        _id(),
        _uuid("observation_id"),
        sa.Column("parameter_code", sa.String(8), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("unit_code", sa.String(16), nullable=False),
        sa.Column("method", sa.String(128), nullable=True),
        sa.ForeignKeyConstraint(["observation_id"], ["field_soil_observations.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("observation_id", "parameter_code", name="uq_field_soil_measurements_parameter"),
        sa.CheckConstraint("parameter_code IN ('N', 'P', 'K', 'OC', 'EC')", name="ck_field_soil_measurements_parameter"),
        sa.CheckConstraint(
            "unit_code IN ('kg_per_ha', 'mg_per_kg', 'percent', 'ds_per_m')", name="ck_field_soil_measurements_unit"
        ),
        sa.CheckConstraint("value >= 0", name="ck_field_soil_measurements_value"),
    )

    op.create_table(
        "field_activities",
        _id(),
        _uuid("field_id"),
        _uuid("crop_cycle_id", nullable=True),
        sa.Column("activity_type", sa.String(32), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        _uuid("created_by_user_id", nullable=True),
        _stamp("created_at"),
        sa.Column("voided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("void_reason", sa.String(500), nullable=True),
        _field_fk(),
        _cycle_fk("fk_field_activities_cycle"),
        _author_fk(),
        sa.CheckConstraint(
            "activity_type IN ('sowing', 'irrigation', 'fertilization', 'pest_control', 'weeding', 'harvest', 'other')",
            name="ck_field_activities_type",
        ),
    )
    op.create_index("ix_field_activities_field_occurred", "field_activities", ["field_id", "occurred_at"])


def downgrade() -> None:
    """Destructive: recorded field history is lost."""

    for table in ("field_activities", "field_soil_measurements", "field_soil_observations", "field_crop_cycles"):
        op.drop_table(table)
