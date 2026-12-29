"""Scope expanded market commodities and retain their import audit trail."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "012_mandi_commodity_scope"
down_revision = "011_governance_knowledge"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("crop_categories", sa.Column("mandi_only", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("mandi_import_runs", sa.Column("added_commodities", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")))


def downgrade() -> None:
    # Never silently expose market-only goods as crops on rollback.
    connection = op.get_bind()
    if connection.execute(sa.text("SELECT EXISTS (SELECT 1 FROM crop_categories WHERE mandi_only)" )).scalar():
        raise RuntimeError("Cannot downgrade while mandi-only categories exist")
    op.drop_column("mandi_import_runs", "added_commodities")
    op.drop_column("crop_categories", "mandi_only")
