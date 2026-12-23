import enum

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base_class import Base


class MortgageEventKind(str, enum.Enum):
    scheduled = "scheduled"
    early = "early"
    adjustment = "adjustment"


class EarlyRepaymentMode(str, enum.Enum):
    reduce_term = "reduce_term"
    reduce_payment = "reduce_payment"


class SavingsProductType(str, enum.Enum):
    savings = "savings"
    deposit = "deposit"


class SavingsCapitalization(str, enum.Enum):
    monthly = "monthly"
    at_maturity = "at_maturity"


class SavingsProductStatus(str, enum.Enum):
    active = "active"
    closed = "closed"


class SavingsEventKind(str, enum.Enum):
    open = "open"
    topup = "topup"
    withdraw = "withdraw"
    transfer_out = "transfer_out"
    transfer_in = "transfer_in"
    rate_change = "rate_change"
    renew = "renew"
    close = "close"


class MortgageLoan(Base):
    __tablename__ = "mortgage_loans"

    id = Column(Integer, primary_key=True, index=True)
    contract_number = Column(String(64), nullable=False, unique=True)
    lender = Column(String(120), nullable=False)
    principal_amount = Column(Numeric(14, 2), nullable=False)
    annual_rate = Column(Numeric(6, 3), nullable=False)
    monthly_payment = Column(Numeric(14, 2), nullable=False)
    payment_day = Column(Integer, nullable=False, default=25)
    issued_on = Column(Date, nullable=False)
    first_payment_on = Column(Date, nullable=False)
    ends_on = Column(Date, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    schedule_items = relationship(
        "MortgageScheduleItem",
        back_populates="loan",
        cascade="all, delete-orphan",
    )
    events = relationship(
        "MortgageEvent",
        back_populates="loan",
        cascade="all, delete-orphan",
    )


class MortgageScheduleItem(Base):
    __tablename__ = "mortgage_schedule_items"
    __table_args__ = (
        UniqueConstraint("loan_id", "sequence_no", name="uq_mortgage_schedule_seq"),
    )

    id = Column(Integer, primary_key=True, index=True)
    loan_id = Column(Integer, ForeignKey("mortgage_loans.id"), nullable=False, index=True)
    sequence_no = Column(Integer, nullable=False)
    due_on = Column(Date, nullable=False, index=True)
    window_end_on = Column(Date, nullable=False)
    total_amount = Column(Numeric(14, 2), nullable=False)
    principal_amount = Column(Numeric(14, 2), nullable=False)
    interest_amount = Column(Numeric(14, 2), nullable=False)
    insurance_amount = Column(Numeric(14, 2), nullable=False, default=0)
    remaining_after = Column(Numeric(14, 2), nullable=False)
    is_fee = Column(Boolean, nullable=False, default=False)

    loan = relationship("MortgageLoan", back_populates="schedule_items")


class MortgageEvent(Base):
    __tablename__ = "mortgage_events"

    id = Column(Integer, primary_key=True, index=True)
    loan_id = Column(Integer, ForeignKey("mortgage_loans.id"), nullable=False, index=True)
    occurred_on = Column(Date, nullable=False, index=True)
    kind = Column(String(24), nullable=False, index=True)
    amount = Column(Numeric(14, 2), nullable=False)
    early_mode = Column(String(24), nullable=True)
    schedule_seq = Column(Integer, nullable=True)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    loan = relationship("MortgageLoan", back_populates="events")


class SavingsProduct(Base):
    __tablename__ = "savings_products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    product_type = Column(String(24), nullable=False, index=True)
    annual_rate = Column(Numeric(6, 3), nullable=False)
    capitalization = Column(String(24), nullable=False)
    opened_on = Column(Date, nullable=False)
    term_months = Column(Integer, nullable=True)
    matures_on = Column(Date, nullable=True)
    status = Column(String(16), nullable=False, default=SavingsProductStatus.active.value)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    events = relationship(
        "SavingsEvent",
        back_populates="product",
        cascade="all, delete-orphan",
        foreign_keys="SavingsEvent.product_id",
    )


class SavingsEvent(Base):
    __tablename__ = "savings_events"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(
        Integer, ForeignKey("savings_products.id"), nullable=False, index=True
    )
    occurred_on = Column(Date, nullable=False, index=True)
    kind = Column(String(24), nullable=False, index=True)
    amount = Column(Numeric(14, 2), nullable=False, default=0)
    annual_rate = Column(Numeric(6, 3), nullable=True)
    counterparty_product_id = Column(
        Integer, ForeignKey("savings_products.id"), nullable=True
    )
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    product = relationship(
        "SavingsProduct",
        back_populates="events",
        foreign_keys=[product_id],
    )


class DepositRateSnapshot(Base):
    __tablename__ = "deposit_rate_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    fetched_at = Column(DateTime(timezone=True), nullable=False, index=True)
    source = Column(String(64), nullable=False)
    payload_json = Column(Text, nullable=False)
