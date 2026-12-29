"""Add categories and verification dates to the curated knowledge catalogue."""

import sqlalchemy as sa
from alembic import op

revision = "013_knowledge_catalogue"
down_revision = "012_mandi_commodity_scope"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("knowledge_documents", sa.Column("category", sa.String(length=64), nullable=False, server_default="general"))
    op.add_column("knowledge_documents", sa.Column("verified_on", sa.Date(), nullable=True))
    op.create_index("ix_knowledge_documents_category", "knowledge_documents", ["category"])


def downgrade() -> None:
    op.drop_index("ix_knowledge_documents_category", table_name="knowledge_documents")
    op.drop_column("knowledge_documents", "verified_on")
    op.drop_column("knowledge_documents", "category")
