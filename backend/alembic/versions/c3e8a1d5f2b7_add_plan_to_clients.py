"""add clients.plan

Plan gating in the client view (review move 17). Nullable: NULL means no plan
set, which shows every client-view surface, so existing clients are
unchanged. Values are "basic" or "executive" (core.constants.CLIENT_PLANS),
validated by the API schema. Column only, no new table, so no RLS change.

Revision ID: c3e8a1d5f2b7
Revises: b7d2e4f60a19
Create Date: 2026-12-16

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'c3e8a1d5f2b7'
down_revision: Union[str, None] = 'b7d2e4f60a19'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("clients", sa.Column("plan", sa.String(length=20), nullable=True))


def downgrade() -> None:
    op.drop_column("clients", "plan")
