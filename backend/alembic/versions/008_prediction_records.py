"""Add owner-scoped prediction history."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "008_prediction_records"
down_revision: Union[str, None] = "007_field_history"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    uuid_type = postgresql.UUID(as_uuid=True)
    op.create_table(
        "prediction_records",
        sa.Column("id", uuid_type, primary_key=True, nullable=False),
        sa.Column("farmer_id", uuid_type, nullable=False),
        sa.Column("field_id", uuid_type, nullable=True),
        sa.Column("crop_cycle_id", uuid_type, nullable=True),
        sa.Column("module_id", sa.String(3), nullable=False),
        sa.Column("prediction_type", sa.String(64), nullable=False),
        sa.Column("model_version", sa.String(128), nullable=False),
        sa.Column("artifact_ref", sa.String(255), nullable=True),
        sa.Column("input_snapshot", postgresql.JSONB(), nullable=False),
        sa.Column("result", postgresql.JSONB(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("explanation", postgresql.JSONB(), nullable=True),
        sa.Column("limitation", sa.Text(), nullable=False),
        sa.Column("media_ref", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["farmer_id"], ["farmers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["field_id"], ["farm_locations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["crop_cycle_id", "field_id"],
            ["field_crop_cycles.id", "field_crop_cycles.field_id"],
            name="fk_prediction_records_cycle",
        ),
        sa.CheckConstraint("module_id IN ('M01', 'M02', 'M03', 'M04', 'M05')", name="ck_prediction_records_module"),
        sa.CheckConstraint("crop_cycle_id IS NULL OR field_id IS NOT NULL", name="ck_prediction_records_cycle_field"),
    )
    op.create_index("ix_prediction_records_farmer_created", "prediction_records", ["farmer_id", "created_at"])
    op.create_index("ix_prediction_records_field_created", "prediction_records", ["field_id", "created_at"])


def downgrade() -> None:
    """Destructive: prediction history is lost."""

    op.drop_table("prediction_records")
