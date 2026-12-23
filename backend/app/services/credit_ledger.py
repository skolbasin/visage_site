from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import List, Optional, Sequence

from app.models.credit import EarlyRepaymentMode, MortgageEvent, MortgageEventKind, MortgageLoan
from app.services.mortgage_schedule import (
    ZERO,
    ScheduleRow,
    add_months,
    build_annuity_schedule,
    money,
    next_payment_date,
    remaining_interest,
    solve_payment_for_term,
)


@dataclass
class MortgageState:
    remaining: Decimal
    monthly_payment: Decimal
    accrual_start: date
    next_due: date
    paid_count: int
    schedule: List[ScheduleRow]


def replay_mortgage(
    loan: MortgageLoan,
    events: Sequence[MortgageEvent],
    as_of: Optional[date] = None,
) -> MortgageState:
    remaining = money(Decimal(loan.principal_amount))
    payment = money(Decimal(loan.monthly_payment))
    accrual_start = loan.issued_on
    next_due = loan.first_payment_on
    paid_count = 0
    ordered = sorted(events, key=lambda item: (item.occurred_on, item.id))
    for event in ordered:
        if as_of is not None and event.occurred_on > as_of:
            break
        amount = money(Decimal(event.amount))
        if event.kind == MortgageEventKind.scheduled.value:
            remaining, payment, accrual_start, next_due, paid_count = _apply_scheduled(
                loan=loan,
                remaining=remaining,
                payment=payment,
                accrual_start=accrual_start,
                next_due=next_due,
                paid_count=paid_count,
                occurred_on=event.occurred_on,
            )
            continue
        if event.kind == MortgageEventKind.early.value:
            remaining = money(max(remaining - amount, ZERO))
            mode = event.early_mode or EarlyRepaymentMode.reduce_term.value
            payment, next_due = _rebuild_after_early(
                loan=loan,
                remaining=remaining,
                payment=payment,
                occurred_on=event.occurred_on,
                next_due=next_due,
                mode=mode,
            )
            accrual_start = event.occurred_on
            continue
        if event.kind == MortgageEventKind.adjustment.value:
            remaining = amount
    schedule = _current_schedule(
        loan=loan,
        remaining=remaining,
        payment=payment,
        accrual_start=accrual_start,
        next_due=next_due,
        paid_count=paid_count,
    )
    return MortgageState(
        remaining=remaining,
        monthly_payment=payment,
        accrual_start=accrual_start,
        next_due=next_due,
        paid_count=paid_count,
        schedule=schedule,
    )


def apply_virtual_early(
    loan: MortgageLoan,
    state: MortgageState,
    amount: Decimal,
    mode: str,
    occurred_on: date,
) -> MortgageState:
    remaining = money(max(state.remaining - money(amount), ZERO))
    payment, next_due = _rebuild_after_early(
        loan=loan,
        remaining=remaining,
        payment=state.monthly_payment,
        occurred_on=occurred_on,
        next_due=state.next_due,
        mode=mode,
    )
    schedule = _current_schedule(
        loan=loan,
        remaining=remaining,
        payment=payment,
        accrual_start=occurred_on,
        next_due=next_due,
        paid_count=state.paid_count,
    )
    return MortgageState(
        remaining=remaining,
        monthly_payment=payment,
        accrual_start=occurred_on,
        next_due=next_due,
        paid_count=state.paid_count,
        schedule=schedule,
    )


def payoff_amount(state: MortgageState, on_date: date, annual_rate_pct: Decimal) -> Decimal:
    from app.services.mortgage_schedule import interest_between

    accrued = interest_between(state.remaining, state.accrual_start, on_date, annual_rate_pct)
    return money(state.remaining + accrued)


def _apply_scheduled(
    loan: MortgageLoan,
    remaining: Decimal,
    payment: Decimal,
    accrual_start: date,
    next_due: date,
    paid_count: int,
    occurred_on: date,
) -> tuple[Decimal, Decimal, date, date, int]:
    schedule = _current_schedule(
        loan=loan,
        remaining=remaining,
        payment=payment,
        accrual_start=accrual_start,
        next_due=next_due,
        paid_count=paid_count,
    )
    if not schedule:
        return remaining, payment, accrual_start, next_due, paid_count
    row = schedule[0]
    remaining = row.remaining_after
    paid_count += 1
    accrual_start = row.due_on if occurred_on < row.due_on else occurred_on
    next_due = next_payment_date(row.due_on)
    return remaining, payment, accrual_start, next_due, paid_count


def _rebuild_after_early(
    loan: MortgageLoan,
    remaining: Decimal,
    payment: Decimal,
    occurred_on: date,
    next_due: date,
    mode: str,
) -> tuple[Decimal, date]:
    if remaining <= ZERO:
        return payment, next_due
    due = next_due if next_due > occurred_on else next_payment_date(occurred_on)
    if mode == EarlyRepaymentMode.reduce_payment.value:
        periods = _remaining_periods(loan.ends_on, due)
        payment = solve_payment_for_term(
            principal=remaining,
            annual_rate_pct=Decimal(loan.annual_rate),
            accrual_start=occurred_on,
            first_due=due,
            periods=max(periods, 1),
        )
    return payment, due


def _current_schedule(
    loan: MortgageLoan,
    remaining: Decimal,
    payment: Decimal,
    accrual_start: date,
    next_due: date,
    paid_count: int,
) -> List[ScheduleRow]:
    if remaining <= ZERO:
        return []
    interest_only = paid_count == 0 and next_due == loan.first_payment_on
    return build_annuity_schedule(
        principal=remaining,
        annual_rate_pct=Decimal(loan.annual_rate),
        monthly_payment=payment,
        accrual_start=accrual_start,
        first_due=next_due,
        start_sequence=paid_count + 1,
        interest_only_first=interest_only,
    )


def _remaining_periods(ends_on: date, next_due: date) -> int:
    if next_due > ends_on:
        return 1
    periods = 0
    cursor = next_due
    while cursor <= ends_on and periods < 600:
        periods += 1
        cursor = next_payment_date(cursor)
    return max(periods, 1)


def schedule_summary(state: MortgageState) -> dict[str, object]:
    rows = state.schedule
    last_due = rows[-1].due_on if rows else None
    return {
        "remaining": state.remaining,
        "monthly_payment": state.monthly_payment,
        "payments_left": len(rows),
        "next_due": rows[0].due_on if rows else None,
        "next_amount": rows[0].total_amount if rows else ZERO,
        "ends_on": last_due,
        "interest_left": remaining_interest(rows),
    }
