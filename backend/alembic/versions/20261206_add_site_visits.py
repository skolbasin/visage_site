"""add anonymous site visit counter

Revision ID: 20261206_site_visits
Revises: 20261123_clients
Create Date: 2026-12-06
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261206_site_visits"
down_revision: Union[str, None] = "20261123_clients"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "site_visits",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("visitor_id", sa.String(length=36), nullable=False),
        sa.Column("source_key", sa.String(length=128), nullable=False),
        sa.Column("source_label", sa.String(length=160), nullable=False),
        sa.Column("landing_path", sa.String(length=200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_site_visits_id", "site_visits", ["id"])
    op.create_index("ix_site_visits_visitor_created", "site_visits", ["visitor_id", "created_at"])
    op.create_index("ix_site_visits_created_at", "site_visits", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_site_visits_created_at", table_name="site_visits")
    op.drop_index("ix_site_visits_visitor_created", table_name="site_visits")
    op.drop_index("ix_site_visits_id", table_name="site_visits")
    op.drop_table("site_visits")
