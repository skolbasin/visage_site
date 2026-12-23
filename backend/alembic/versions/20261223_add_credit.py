"""add mortgage and savings tables

Revision ID: 20261223_credit
Revises: 20261206_site_visits
Create Date: 2026-12-23
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261223_credit"
down_revision: Union[str, None] = "20261206_site_visits"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "mortgage_loans",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("contract_number", sa.String(length=64), nullable=False),
        sa.Column("lender", sa.String(length=120), nullable=False),
        sa.Column("principal_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("annual_rate", sa.Numeric(6, 3), nullable=False),
        sa.Column("monthly_payment", sa.Numeric(14, 2), nullable=False),
        sa.Column("payment_day", sa.Integer(), nullable=False),
        sa.Column("issued_on", sa.Date(), nullable=False),
        sa.Column("first_payment_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("contract_number"),
    )
    op.create_index("ix_mortgage_loans_id", "mortgage_loans", ["id"])

    op.create_table(
        "mortgage_schedule_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("loan_id", sa.Integer(), nullable=False),
        sa.Column("sequence_no", sa.Integer(), nullable=False),
        sa.Column("due_on", sa.Date(), nullable=False),
        sa.Column("window_end_on", sa.Date(), nullable=False),
        sa.Column("total_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("principal_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("interest_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("insurance_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("remaining_after", sa.Numeric(14, 2), nullable=False),
        sa.Column("is_fee", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["loan_id"], ["mortgage_loans.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("loan_id", "sequence_no", name="uq_mortgage_schedule_seq"),
    )
    op.create_index("ix_mortgage_schedule_items_id", "mortgage_schedule_items", ["id"])
    op.create_index("ix_mortgage_schedule_items_loan_id", "mortgage_schedule_items", ["loan_id"])
    op.create_index("ix_mortgage_schedule_items_due_on", "mortgage_schedule_items", ["due_on"])

    op.create_table(
        "mortgage_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("loan_id", sa.Integer(), nullable=False),
        sa.Column("occurred_on", sa.Date(), nullable=False),
        sa.Column("kind", sa.String(length=24), nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("early_mode", sa.String(length=24), nullable=True),
        sa.Column("schedule_seq", sa.Integer(), nullable=True),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.ForeignKeyConstraint(["loan_id"], ["mortgage_loans.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_mortgage_events_id", "mortgage_events", ["id"])
    op.create_index("ix_mortgage_events_loan_id", "mortgage_events", ["loan_id"])
    op.create_index("ix_mortgage_events_occurred_on", "mortgage_events", ["occurred_on"])
    op.create_index("ix_mortgage_events_kind", "mortgage_events", ["kind"])

    op.create_table(
        "savings_products",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("product_type", sa.String(length=24), nullable=False),
        sa.Column("annual_rate", sa.Numeric(6, 3), nullable=False),
        sa.Column("capitalization", sa.String(length=24), nullable=False),
        sa.Column("opened_on", sa.Date(), nullable=False),
        sa.Column("term_months", sa.Integer(), nullable=True),
        sa.Column("matures_on", sa.Date(), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_savings_products_id", "savings_products", ["id"])
    op.create_index("ix_savings_products_product_type", "savings_products", ["product_type"])

    op.create_table(
        "savings_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("occurred_on", sa.Date(), nullable=False),
        sa.Column("kind", sa.String(length=24), nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("annual_rate", sa.Numeric(6, 3), nullable=True),
        sa.Column("counterparty_product_id", sa.Integer(), nullable=True),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.ForeignKeyConstraint(["product_id"], ["savings_products.id"]),
        sa.ForeignKeyConstraint(["counterparty_product_id"], ["savings_products.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_savings_events_id", "savings_events", ["id"])
    op.create_index("ix_savings_events_product_id", "savings_events", ["product_id"])
    op.create_index("ix_savings_events_occurred_on", "savings_events", ["occurred_on"])
    op.create_index("ix_savings_events_kind", "savings_events", ["kind"])


def downgrade() -> None:
    op.drop_table("savings_events")
    op.drop_table("savings_products")
    op.drop_table("mortgage_events")
    op.drop_table("mortgage_schedule_items")
    op.drop_table("mortgage_loans")
