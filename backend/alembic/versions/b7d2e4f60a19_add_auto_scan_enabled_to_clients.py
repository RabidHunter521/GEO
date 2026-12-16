"""add clients.auto_scan_enabled

Scheduled scans (CLAUDE.md §5). The per-client switch that lets the daily beat
task queue a scan when the client's scan_cadence_days has passed. Off by
default, so no existing client is scanned automatically until an admin turns
it on. Column only, no new table, so no RLS change.

Revision ID: b7d2e4f60a19
Revises: ac7cdea98200
Create Date: 2026-12-16

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'b7d2e4f60a19'
down_revision: Union[str, None] = 'ac7cdea98200'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "clients",
        sa.Column(
            "auto_scan_enabled",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )


def downgrade() -> None:
    op.drop_column("clients", "auto_scan_enabled")
