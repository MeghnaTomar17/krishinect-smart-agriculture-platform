"""Add Google identities and short-lived OIDC flow state."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "014_google_oidc"
down_revision = "013_knowledge_catalogue"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("users", "hashed_password", existing_type=sa.String(255), nullable=True)
    op.create_table(
        "google_identities",
        sa.Column("subject", sa.String(255), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "google_auth_flows",
        sa.Column("state_hash", sa.String(64), primary_key=True),
        sa.Column("browser_hash", sa.String(64), nullable=False),
        sa.Column("nonce_hash", sa.String(64), nullable=False),
        sa.Column("verifier", sa.String(128)),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("auth_sessions.id", ondelete="CASCADE")),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("(user_id IS NULL) = (session_id IS NULL)", name="ck_google_flow_link_binding"),
    )
    op.create_index("ix_google_auth_flows_expires_at", "google_auth_flows", ["expires_at"])
    op.create_table(
        "google_onboarding",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("subject", sa.String(255), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("display_name", sa.String(255), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_google_onboarding_expires_at", "google_onboarding", ["expires_at"])


def downgrade() -> None:
    # Never delete identities or strand a passwordless account on rollback.
    count = op.get_bind().execute(sa.text("SELECT count(*) FROM google_identities")).scalar_one()
    if count:
        raise RuntimeError("Cannot downgrade with Google identities; preserve accounts and use a forward fix")
    op.drop_table("google_onboarding")
    op.drop_table("google_auth_flows")
    op.drop_table("google_identities")
    op.alter_column("users", "hashed_password", existing_type=sa.String(255), nullable=False)
