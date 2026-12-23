from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable, List, Optional, Sequence

TWOPLACES = Decimal("0.01")
ZERO = Decimal("0.00")
DEFAULT_PAYMENT = Decimal("36203.40")
DEFAULT_RATE = Decimal("4.6")
DEFAULT_PRINCIPAL = Decimal("7062089.00")
ISSUE_DATE = date(2026, 12, 21)
FIRST_PAYMENT_DATE = date(2026, 12, 25)
PAYMENT_DAY = 25

INSURANCE_BY_SEQ = {
    12: Decimal("59856.35"),
    24: Decimal("58853.13"),
    36: Decimal("57801.15"),
    48: Decimal("56700.51"),
    60: Decimal("55548.15"),
    72: Decimal("54342.47"),
    84: Decimal("53078.62"),
    96: Decimal("51756.09"),
    108: Decimal("50371.44"),
    120: Decimal("48922.47"),
    132: Decimal("47404.06"),
    144: Decimal("45814.93"),
    156: Decimal("44151.14"),
    168: Decimal("42409.86"),
    180: Decimal("40585.55"),
    192: Decimal("38676.07"),
    204: Decimal("36676.88"),
    216: Decimal("34584.34"),
    228: Decimal("32392.47"),
    240: Decimal("30098.07"),
    252: Decimal("27695.87"),
    264: Decimal("25181.26"),
    276: Decimal("22547.73"),
    288: Decimal("19790.80"),
    300: Decimal("16904.34"),
    312: Decimal("13882.59"),
    324: Decimal("10718.36"),
    336: Decimal("7405.66"),
    348: Decimal("3937.32"),
    360: Decimal("306.17"),
}


def money(value: Decimal) -> Decimal:
    return value.quantize(TWOPLACES, rounding=ROUND_HALF_UP)


def is_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def add_months(value: date, months: int) -> date:
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    last_day = _last_day_of_month(year, month)
    return date(year, month, min(value.day, last_day))


def next_payment_date(value: date) -> date:
    year = value.year
    month = value.month + 1
    if month == 13:
        year += 1
        month = 1
    last_day = _last_day_of_month(year, month)
    return date(year, month, min(PAYMENT_DAY, last_day))


def payment_window_end(due_on: date) -> date:
    weekday = due_on.weekday()
    if weekday == 5:
        return due_on + timedelta(days=2)
    if weekday == 6:
        return due_on + timedelta(days=1)
    return due_on


def interest_between(
    balance: Decimal,
    start: date,
    end: date,
    annual_rate_pct: Decimal,
) -> Decimal:
    if balance <= ZERO or end <= start:
        return ZERO
    rate = annual_rate_pct / Decimal("100")
    total = Decimal("0")
    cursor = start
    while cursor < end:
        cursor += timedelta(days=1)
        denominator = Decimal(366 if is_leap(cursor.year) else 365)
        total += balance * rate / denominator
    return money(total)


@dataclass(frozen=True)
class ScheduleRow:
    sequence_no: int
    due_on: date
    window_end_on: date
    total_amount: Decimal
    principal_amount: Decimal
    interest_amount: Decimal
    insurance_amount: Decimal
    remaining_after: Decimal
    is_fee: bool = False


def build_annuity_schedule(
    principal: Decimal,
    annual_rate_pct: Decimal,
    monthly_payment: Decimal,
    accrual_start: date,
    first_due: date,
    start_sequence: int = 1,
    interest_only_first: bool = False,
    max_rows: int = 600,
) -> List[ScheduleRow]:
    rows: List[ScheduleRow] = []
    balance = money(principal)
    prev = accrual_start
    due = first_due
    sequence = start_sequence
    first = True
    while balance > ZERO and len(rows) < max_rows:
        interest = interest_between(balance, prev, due, annual_rate_pct)
        if first and interest_only_first:
            principal_part = ZERO
            payment = interest
        else:
            principal_part = monthly_payment - interest
            if principal_part >= balance:
                principal_part = balance
                payment = money(principal_part + interest)
            else:
                payment = monthly_payment
                principal_part = money(max(principal_part, ZERO))
        balance = money(balance - principal_part)
        rows.append(
            ScheduleRow(
                sequence_no=sequence,
                due_on=due,
                window_end_on=payment_window_end(due),
                total_amount=money(payment),
                principal_amount=money(principal_part),
                interest_amount=interest,
                insurance_amount=INSURANCE_BY_SEQ.get(sequence, ZERO),
                remaining_after=balance,
            )
        )
        prev = due
        due = next_payment_date(due)
        sequence += 1
        first = False
    return rows


def original_vtb_schedule() -> List[ScheduleRow]:
    fee = ScheduleRow(
        sequence_no=0,
        due_on=ISSUE_DATE,
        window_end_on=ISSUE_DATE,
        total_amount=Decimal("20602.12"),
        principal_amount=ZERO,
        interest_amount=ZERO,
        insurance_amount=Decimal("20602.12"),
        remaining_after=DEFAULT_PRINCIPAL,
        is_fee=True,
    )
    body = build_annuity_schedule(
        principal=DEFAULT_PRINCIPAL,
        annual_rate_pct=DEFAULT_RATE,
        monthly_payment=DEFAULT_PAYMENT,
        accrual_start=ISSUE_DATE,
        first_due=FIRST_PAYMENT_DATE,
        start_sequence=1,
        interest_only_first=True,
    )
    return [fee] + body


def solve_payment_for_term(
    principal: Decimal,
    annual_rate_pct: Decimal,
    accrual_start: date,
    first_due: date,
    periods: int,
) -> Decimal:
    if principal <= ZERO or periods <= 0:
        return ZERO
    first_interest = interest_between(
        principal, accrual_start, first_due, annual_rate_pct
    )
    low = money(max(principal / Decimal(periods), first_interest + TWOPLACES))
    high = principal + first_interest * Decimal(periods)
    if high < low:
        high = principal
    best = high
    for _ in range(40):
        mid = money((low + high) / Decimal(2))
        rows = build_annuity_schedule(
            principal=principal,
            annual_rate_pct=annual_rate_pct,
            monthly_payment=mid,
            accrual_start=accrual_start,
            first_due=first_due,
            interest_only_first=False,
            max_rows=periods + 2,
        )
        leftover = rows[-1].remaining_after if rows else principal
        if leftover > ZERO or len(rows) > periods:
            low = mid
        else:
            best = mid
            high = mid
        if high - low <= TWOPLACES:
            break
    return money(best)


def remaining_interest(rows: Sequence[ScheduleRow]) -> Decimal:
    total = ZERO
    for row in rows:
        total += row.interest_amount
    return money(total)


def _last_day_of_month(year: int, month: int) -> int:
    if month == 12:
        return 31
    return (date(year, month + 1, 1) - timedelta(days=1)).day


def contractual_due_dates(rows: Iterable[ScheduleRow]) -> List[date]:
    return [row.due_on for row in rows if not row.is_fee]
