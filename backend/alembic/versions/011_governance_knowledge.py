"""Add moderation reports, admin audit and the knowledge corpus tables."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "011_governance_knowledge"
down_revision: Union[str, None] = "010_mandi_provenance"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _id() -> sa.Column:
    return sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False)


def _uuid(name: str, nullable: bool = False) -> sa.Column:
    return sa.Column(name, postgresql.UUID(as_uuid=True), nullable=nullable)


def _created() -> sa.Column:
    return sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


def upgrade() -> None:
    op.create_table(
        "moderation_reports",
        _id(),
        _uuid("reporter_id"),
        _uuid("listing_id"),
        sa.Column("reason", sa.String(500), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("resolution_note", sa.String(500), nullable=True),
        _uuid("resolved_by", nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        _created(),
        sa.ForeignKeyConstraint(["reporter_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["listing_id"], ["crop_listings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["resolved_by"], ["users.id"], ondelete="SET NULL"),
        sa.CheckConstraint("status IN ('open', 'resolved', 'dismissed')", name="ck_moderation_reports_status"),
    )
    op.create_index("ix_moderation_reports_status_created", "moderation_reports", ["status", "created_at"])

    op.create_table(
        "admin_audit_events",
        _id(),
        _uuid("actor_id", nullable=True),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("target_type", sa.String(32), nullable=False),
        _uuid("target_id"),
        sa.Column("reason", sa.String(500), nullable=False),
        _created(),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_admin_audit_events_created", "admin_audit_events", ["created_at"])

    op.create_table(
        "knowledge_documents",
        _id(),
        sa.Column("source_key", sa.String(128), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("publisher", sa.String(255), nullable=False),
        sa.Column("licence", sa.String(255), nullable=False),
        sa.Column("url", sa.String(512), nullable=True),
        sa.Column("region", sa.String(128), nullable=True),
        sa.Column("crop", sa.String(128), nullable=True),
        sa.Column("published_on", sa.Date(), nullable=True),
        sa.Column("content_sha256", sa.String(64), nullable=False),
        _created(),
        sa.UniqueConstraint("source_key", name="uq_knowledge_documents_source_key"),
    )
    op.create_table(
        "knowledge_chunks",
        _id(),
        _uuid("document_id"),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("section", sa.String(255), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["knowledge_documents.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("document_id", "position", name="uq_knowledge_chunks_document_position"),
    )
    op.execute(
        "CREATE INDEX ix_knowledge_chunks_search ON knowledge_chunks "
        "USING gin (to_tsvector('english', coalesce(section, '') || ' ' || content))"
    )


def downgrade() -> None:
    """Destructive: reports, the audit trail and the indexed corpus are lost."""

    for table in ("knowledge_chunks", "knowledge_documents", "admin_audit_events", "moderation_reports"):
        op.drop_table(table)
