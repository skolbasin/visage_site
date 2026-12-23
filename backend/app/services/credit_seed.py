from datetime import date
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.credit import MortgageLoan, MortgageScheduleItem
from app.services.mortgage_schedule import (
    DEFAULT_PAYMENT,
    DEFAULT_PRINCIPAL,
    DEFAULT_RATE,
    FIRST_PAYMENT_DATE,
    ISSUE_DATE,
    original_vtb_schedule,
)

CONTRACT_NUMBER = "И634/1190-0000613"
LENDER = "ВТБ (ПАО)"


def ensure_mortgage_seed(db: Session) -> MortgageLoan:
    loan = (
        db.query(MortgageLoan)
        .filter(MortgageLoan.contract_number == CONTRACT_NUMBER)
        .first()
    )
    if loan is not None:
        return loan
    rows = original_vtb_schedule()
    last_due = rows[-1].due_on
    loan = MortgageLoan(
        contract_number=CONTRACT_NUMBER,
        lender=LENDER,
        principal_amount=DEFAULT_PRINCIPAL,
        annual_rate=DEFAULT_RATE,
        monthly_payment=DEFAULT_PAYMENT,
        payment_day=25,
        issued_on=ISSUE_DATE,
        first_payment_on=FIRST_PAYMENT_DATE,
        ends_on=last_due,
    )
    db.add(loan)
    try:
        db.flush()
        for row in rows:
            db.add(
                MortgageScheduleItem(
                    loan_id=loan.id,
                    sequence_no=row.sequence_no,
                    due_on=row.due_on,
                    window_end_on=row.window_end_on,
                    total_amount=row.total_amount,
                    principal_amount=row.principal_amount,
                    interest_amount=row.interest_amount,
                    insurance_amount=row.insurance_amount,
                    remaining_after=row.remaining_after,
                    is_fee=row.is_fee,
                )
            )
        db.commit()
    except IntegrityError:
        db.rollback()
        loan = (
            db.query(MortgageLoan)
            .filter(MortgageLoan.contract_number == CONTRACT_NUMBER)
            .first()
        )
        if loan is None:
            raise
        return loan
    db.refresh(loan)
    return loan


def original_end_date() -> date:
    return original_vtb_schedule()[-1].due_on


def original_principal() -> Decimal:
    return DEFAULT_PRINCIPAL
