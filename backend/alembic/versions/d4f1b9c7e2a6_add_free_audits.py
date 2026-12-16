"""add free_audits: the public free AI visibility check (lead magnet)

One row per check a visitor runs from seenby.my. Not client-scoped and holds
no IP, email or AI answer text — only what the visitor typed and the
per-question Seen by AI / Not seen by AI outcome.

Revision ID: d4f1b9c7e2a6
Revises: c3e8a1d5f2b7
Create Date: 2026-12-16 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "d4f1b9c7e2a6"
down_revision: Union[str, None] = "c3e8a1d5f2b7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "free_audits",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("domain", sa.String(length=255), nullable=False),
        sa.Column("business_name", sa.String(length=80), nullable=False),
        sa.Column("industry", sa.String(length=60), nullable=False),
        sa.Column("location", sa.String(length=60), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="pending"),
        sa.Column("results", sa.JSON(), nullable=True),
        sa.Column("seen_count", sa.Integer(), nullable=True),
        sa.Column("question_count", sa.Integer(), nullable=True),
        sa.Column("error", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_free_audits_domain", "free_audits", ["domain"])
    op.create_index("ix_free_audits_created_at", "free_audits", ["created_at"])

    # CLAUDE.md §8: every new table gets RLS, and anon is revoked only where
    # that role exists (a bare REVOKE fails boot on plain Postgres).
    op.execute("ALTER TABLE free_audits ENABLE ROW LEVEL SECURITY;")
    op.execute(
        "DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') "
        "THEN EXECUTE 'REVOKE ALL ON TABLE free_audits FROM anon'; END IF; END $$;"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE free_audits DISABLE ROW LEVEL SECURITY;")
    op.drop_index("ix_free_audits_created_at", table_name="free_audits")
    op.drop_index("ix_free_audits_domain", table_name="free_audits")
    op.drop_table("free_audits")
