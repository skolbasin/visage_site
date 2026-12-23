"""add deposit rate snapshots

Revision ID: 20261223_deposit_rates
Revises: 20261223_credit
Create Date: 2026-12-23
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261223_deposit_rates"
down_revision: Union[str, None] = "20261223_credit"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "deposit_rate_snapshots",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source", sa.String(length=64), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_deposit_rate_snapshots_id", "deposit_rate_snapshots", ["id"])
    op.create_index(
        "ix_deposit_rate_snapshots_fetched_at",
        "deposit_rate_snapshots",
        ["fetched_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_deposit_rate_snapshots_fetched_at", table_name="deposit_rate_snapshots")
    op.drop_index("ix_deposit_rate_snapshots_id", table_name="deposit_rate_snapshots")
    op.drop_table("deposit_rate_snapshots")
