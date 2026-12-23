from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Dict, List, Optional, Sequence

from app.models.credit import (
    SavingsCapitalization,
    SavingsEvent,
    SavingsEventKind,
    SavingsProduct,
    SavingsProductStatus,
    SavingsProductType,
)
from app.services.mortgage_schedule import ZERO, add_months, money


CREDIT_KINDS = {
    SavingsEventKind.open.value,
    SavingsEventKind.topup.value,
    SavingsEventKind.transfer_in.value,
}
DEBIT_KINDS = {
    SavingsEventKind.withdraw.value,
    SavingsEventKind.transfer_out.value,
    SavingsEventKind.close.value,
}


@dataclass
class ProductSnapshot:
    product_id: int
    name: str
    product_type: str
    annual_rate: Decimal
    capitalization: str
    opened_on: date
    term_months: Optional[int]
    matures_on: Optional[date]
    status: str
    cash_balance: Decimal
    accrued_interest: Decimal
    balance: Decimal


def snapshot_product(
    product: SavingsProduct,
    events: Sequence[SavingsEvent],
    as_of: date,
) -> ProductSnapshot:
    cash = ZERO
    rate = Decimal(product.annual_rate)
    last_cap = product.opened_on
    ordered = sorted(events, key=lambda item: (item.occurred_on, item.id))
    for event in ordered:
        if event.occurred_on > as_of:
            break
        cash = _apply_cash_event(cash, event)
        if event.kind == SavingsEventKind.rate_change.value and event.annual_rate is not None:
            rate = Decimal(event.annual_rate)
        if event.kind in {SavingsEventKind.open.value, SavingsEventKind.renew.value}:
            last_cap = event.occurred_on
    accrued = accrued_interest(
        balance=cash,
        annual_rate=rate,
        start=last_cap,
        end=as_of,
        capitalization=product.capitalization,
        matures_on=product.matures_on,
    )
    status = product.status
    if cash <= ZERO and status == SavingsProductStatus.active.value:
        status = product.status
    return ProductSnapshot(
        product_id=product.id,
        name=product.name,
        product_type=product.product_type,
        annual_rate=rate,
        capitalization=product.capitalization,
        opened_on=product.opened_on,
        term_months=product.term_months,
        matures_on=product.matures_on,
        status=status,
        cash_balance=cash,
        accrued_interest=accrued,
        balance=money(cash + accrued),
    )


def accrued_interest(
    balance: Decimal,
    annual_rate: Decimal,
    start: date,
    end: date,
    capitalization: str,
    matures_on: Optional[date],
) -> Decimal:
    if balance <= ZERO or end <= start:
        return ZERO
    if capitalization == SavingsCapitalization.at_maturity.value and matures_on and end < matures_on:
        horizon = end
    else:
        horizon = end
    return _interest_actual(balance, annual_rate, start, horizon)


def project_products(
    snapshots: Sequence[ProductSnapshot],
    start: date,
    end: date,
) -> Dict[date, Decimal]:
    totals: Dict[date, Decimal] = {}
    states = [_ProjectionState.from_snapshot(item) for item in snapshots if item.status == "active"]
    cursor = start
    while cursor <= end:
        total = ZERO
        for state in states:
            state.advance_to(cursor)
            total += state.balance
        totals[cursor] = money(total)
        cursor += timedelta(days=1)
    return totals


def project_month_ends(
    snapshots: Sequence[ProductSnapshot],
    start: date,
    months: int,
) -> List[tuple[date, Decimal]]:
    points: List[tuple[date, Decimal]] = []
    states = [_ProjectionState.from_snapshot(item) for item in snapshots if item.status == "active"]
    cursor = start
    for _ in range(months + 1):
        total = ZERO
        for state in states:
            state.advance_to(cursor)
            total += state.balance
        points.append((cursor, money(total)))
        cursor = add_months(cursor, 1)
    return points


class _ProjectionState:
    def __init__(
        self,
        balance: Decimal,
        rate: Decimal,
        capitalization: str,
        product_type: str,
        term_months: Optional[int],
        matures_on: Optional[date],
        as_of: date,
    ) -> None:
        self.balance = balance
        self.rate = rate
        self.capitalization = capitalization
        self.product_type = product_type
        self.term_months = term_months
        self.matures_on = matures_on
        self.as_of = as_of
        self.accrued = ZERO

    @classmethod
    def from_snapshot(cls, snapshot: ProductSnapshot) -> "_ProjectionState":
        state = cls(
            balance=snapshot.cash_balance,
            rate=snapshot.annual_rate,
            capitalization=snapshot.capitalization,
            product_type=snapshot.product_type,
            term_months=snapshot.term_months,
            matures_on=snapshot.matures_on,
            as_of=snapshot.opened_on,
        )
        state.balance = snapshot.cash_balance
        state.accrued = snapshot.accrued_interest
        return state

    def advance_to(self, target: date) -> None:
        if target <= self.as_of:
            return
        cursor = self.as_of
        while cursor < target:
            cursor += timedelta(days=1)
            self.accrued = money(
                self.accrued + _daily_interest(self.balance, self.rate, cursor)
            )
            if self._should_capitalize(cursor):
                self.balance = money(self.balance + self.accrued)
                self.accrued = ZERO
                self._renew_if_needed(cursor)
        self.as_of = target

    def _should_capitalize(self, on_date: date) -> bool:
        if self.capitalization == SavingsCapitalization.monthly.value:
            return on_date.day == 1 or (
                self.matures_on is not None and on_date == self.matures_on
            )
        return self.matures_on is not None and on_date >= self.matures_on

    def _renew_if_needed(self, on_date: date) -> None:
        if self.product_type != SavingsProductType.deposit.value:
            return
        if self.matures_on is None or on_date < self.matures_on:
            return
        months = self.term_months or 12
        self.matures_on = add_months(self.matures_on, months)

    @property
    def total(self) -> Decimal:
        return money(self.balance + self.accrued)


def _apply_cash_event(cash: Decimal, event: SavingsEvent) -> Decimal:
    amount = money(Decimal(event.amount or 0))
    if event.kind in CREDIT_KINDS:
        return money(cash + amount)
    if event.kind in DEBIT_KINDS:
        return money(max(cash - amount, ZERO))
    return cash


def _interest_actual(balance: Decimal, annual_rate: Decimal, start: date, end: date) -> Decimal:
    total = ZERO
    cursor = start
    while cursor < end:
        cursor += timedelta(days=1)
        total += _daily_interest(balance, annual_rate, cursor)
    return money(total)


def _daily_interest(balance: Decimal, annual_rate: Decimal, on_date: date) -> Decimal:
    from app.services.mortgage_schedule import is_leap

    denominator = Decimal(366 if is_leap(on_date.year) else 365)
    return balance * (annual_rate / Decimal("100")) / denominator
