from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import List, Optional, Sequence

from sqlalchemy.orm import Session, selectinload

from app.models.credit import (
    EarlyRepaymentMode,
    MortgageEvent,
    MortgageLoan,
    MortgageScheduleItem,
    SavingsEvent,
    SavingsProduct,
    SavingsProductStatus,
)
from app.services.credit_ledger import (
    MortgageState,
    apply_virtual_early,
    payoff_amount,
    replay_mortgage,
    schedule_summary,
)
from app.services.credit_seed import ensure_mortgage_seed
from app.services.mortgage_schedule import ZERO, money, remaining_interest
from app.services.moscow_time import moscow_today
from app.services.savings_projection import ProductSnapshot, snapshot_product


ASSUMPTIONS = (
    "Срочные вклады в прогнозе продлеваются на тот же срок и ту же ставку, "
    "пока условия не изменены на платформе. Будущие пополнения не учитываются, "
    "пока они не внесены в историю."
)


def load_loan(db: Session) -> MortgageLoan:
    ensure_mortgage_seed(db)
    loan = (
        db.query(MortgageLoan)
        .options(selectinload(MortgageLoan.events), selectinload(MortgageLoan.schedule_items))
        .first()
    )
    if loan is None:
        raise RuntimeError("mortgage seed failed")
    return loan


def load_products(db: Session) -> List[SavingsProduct]:
    return (
        db.query(SavingsProduct)
        .options(selectinload(SavingsProduct.events))
        .order_by(SavingsProduct.id.asc())
        .all()
    )


def build_overview(
    db: Session,
    early_mode: str = EarlyRepaymentMode.reduce_term.value,
    as_of: Optional[date] = None,
) -> dict[str, object]:
    today = as_of or moscow_today()
    loan = load_loan(db)
    state = replay_mortgage(loan, loan.events, as_of=today)
    products = [
        snapshot_product(product, product.events, today)
        for product in load_products(db)
        if product.status == SavingsProductStatus.active.value
    ]
    savings_total = money(sum((item.balance for item in products), ZERO))
    baseline = schedule_summary(state)
    early = _early_scenario(loan, state, savings_total, early_mode, today)
    save_and_close = _save_and_close_scenario(loan, state, products, today)
    next_item = state.schedule[0] if state.schedule else None
    return {
        "as_of": today.isoformat(),
        "loan": {
            "contract_number": loan.contract_number,
            "lender": loan.lender,
            "annual_rate": str(loan.annual_rate),
            "principal_amount": str(loan.principal_amount),
            "issued_on": loan.issued_on.isoformat(),
            "payment_day": loan.payment_day,
        },
        "baseline": _serialize_summary(baseline),
        "early_from_savings": early,
        "save_and_close": save_and_close,
        "savings_total": str(savings_total),
        "products": [_serialize_product(item) for item in products],
        "next_payment": None
        if next_item is None
        else {
            "due_on": next_item.due_on.isoformat(),
            "window_end_on": next_item.window_end_on.isoformat(),
            "amount": str(next_item.total_amount),
            "insurance_amount": str(next_item.insurance_amount),
        },
        "assumptions": ASSUMPTIONS,
        "early_mode": early_mode,
    }


def original_schedule_payload(db: Session) -> List[dict[str, object]]:
    loan = load_loan(db)
    items = sorted(loan.schedule_items, key=lambda item: item.sequence_no)
    return [_serialize_schedule_item(item) for item in items]


def current_schedule_payload(db: Session, as_of: Optional[date] = None) -> List[dict[str, object]]:
    today = as_of or moscow_today()
    loan = load_loan(db)
    state = replay_mortgage(loan, loan.events, as_of=today)
    return [_serialize_row(row) for row in state.schedule]


def history_payload(db: Session) -> List[dict[str, object]]:
    loan = load_loan(db)
    rows: List[dict[str, object]] = []
    for event in loan.events:
        rows.append(
            {
                "id": "m-{id}".format(id=event.id),
                "source": "mortgage",
                "occurred_on": event.occurred_on.isoformat(),
                "kind": event.kind,
                "amount": str(event.amount),
                "early_mode": event.early_mode,
                "comment": event.comment,
                "product_id": None,
                "product_name": None,
            }
        )
    for product in load_products(db):
        for event in product.events:
            rows.append(
                {
                    "id": "s-{id}".format(id=event.id),
                    "source": "savings",
                    "occurred_on": event.occurred_on.isoformat(),
                    "kind": event.kind,
                    "amount": str(event.amount),
                    "early_mode": None,
                    "comment": event.comment,
                    "product_id": product.id,
                    "product_name": product.name,
                }
            )
    rows.sort(key=lambda item: (item["occurred_on"], item["id"]), reverse=True)
    return rows


def _early_scenario(
    loan: MortgageLoan,
    state: MortgageState,
    savings_total: Decimal,
    early_mode: str,
    today: date,
) -> dict[str, object]:
    if savings_total <= ZERO or state.remaining <= ZERO:
        return {
            "available": False,
            "reason": "На накоплениях пока нет суммы для досрочного погашения.",
        }
    amount = min(savings_total, payoff_amount(state, today, Decimal(loan.annual_rate)))
    projected = apply_virtual_early(loan, state, amount, early_mode, today)
    summary = schedule_summary(projected)
    baseline_interest = remaining_interest(state.schedule)
    return {
        "available": True,
        "amount": str(amount),
        "mode": early_mode,
        "closes_fully": projected.remaining <= ZERO,
        **_serialize_summary(summary),
        "interest_saved": str(money(baseline_interest - remaining_interest(projected.schedule))),
    }


def _save_and_close_scenario(
    loan: MortgageLoan,
    state: MortgageState,
    products: Sequence[ProductSnapshot],
    today: date,
) -> dict[str, object]:
    if not products or state.remaining <= ZERO:
        return {
            "available": False,
            "reason": "Добавьте накопления, чтобы посчитать дату полного закрытия.",
            "assumptions": ASSUMPTIONS,
        }
    rate = Decimal(loan.annual_rate)
    current = state
    horizon = loan.ends_on + timedelta(days=370)
    cursor = today
    projections = _projection_states(products, today)
    while cursor <= horizon and current.remaining > ZERO:
        savings_total = _advance_projections(projections, cursor)
        need = payoff_amount(current, cursor, rate)
        if savings_total >= need:
            months = _months_between(today, cursor)
            return {
                "available": True,
                "close_on": cursor.isoformat(),
                "months_left": months,
                "savings_on_close": str(savings_total),
                "payoff_amount": str(need),
                "assumptions": ASSUMPTIONS,
            }
        if current.schedule and cursor == current.schedule[0].due_on:
            current = replay_after_due(loan, current)
        cursor += timedelta(days=1)
    return {
        "available": False,
        "reason": "При текущих накоплениях и ставках вклад не догоняет остаток долга до конца договора.",
        "assumptions": ASSUMPTIONS,
    }


def replay_after_due(loan: MortgageLoan, state: MortgageState) -> MortgageState:
    if not state.schedule:
        return state
    row = state.schedule[0]
    remaining = row.remaining_after
    next_due = current_next_due(row.due_on)
    schedule = state.schedule[1:]
    return MortgageState(
        remaining=remaining,
        monthly_payment=state.monthly_payment,
        accrual_start=row.due_on,
        next_due=next_due,
        paid_count=state.paid_count + 1,
        schedule=schedule,
    )


def current_next_due(due_on: date) -> date:
    from app.services.mortgage_schedule import next_payment_date

    return next_payment_date(due_on)


def _projection_states(snapshots: Sequence[ProductSnapshot], start: date) -> list:
    from app.services.savings_projection import _ProjectionState

    states = []
    for snapshot in snapshots:
        state = _ProjectionState.from_snapshot(snapshot)
        state.as_of = start
        states.append(state)
    return states


def _advance_projections(states: list, on_date: date) -> Decimal:
    total = ZERO
    for state in states:
        state.advance_to(on_date)
        total += state.total
    return money(total)


def _months_between(start: date, end: date) -> int:
    return (end.year - start.year) * 12 + (end.month - start.month)


def _serialize_summary(summary: dict[str, object]) -> dict[str, object]:
    payload = {}
    for key, value in summary.items():
        if isinstance(value, Decimal):
            payload[key] = str(value)
        elif isinstance(value, date):
            payload[key] = value.isoformat()
        else:
            payload[key] = value
    return payload


def _serialize_product(item: ProductSnapshot) -> dict[str, object]:
    return {
        "id": item.product_id,
        "name": item.name,
        "product_type": item.product_type,
        "annual_rate": str(item.annual_rate),
        "capitalization": item.capitalization,
        "opened_on": item.opened_on.isoformat(),
        "term_months": item.term_months,
        "matures_on": item.matures_on.isoformat() if item.matures_on else None,
        "status": item.status,
        "cash_balance": str(item.cash_balance),
        "accrued_interest": str(item.accrued_interest),
        "balance": str(item.balance),
    }


def _serialize_schedule_item(item: MortgageScheduleItem) -> dict[str, object]:
    return {
        "sequence_no": item.sequence_no,
        "due_on": item.due_on.isoformat(),
        "window_end_on": item.window_end_on.isoformat(),
        "total_amount": str(item.total_amount),
        "principal_amount": str(item.principal_amount),
        "interest_amount": str(item.interest_amount),
        "insurance_amount": str(item.insurance_amount),
        "remaining_after": str(item.remaining_after),
        "is_fee": item.is_fee,
    }


def _serialize_row(row: object) -> dict[str, object]:
    return {
        "sequence_no": row.sequence_no,
        "due_on": row.due_on.isoformat(),
        "window_end_on": row.window_end_on.isoformat(),
        "total_amount": str(row.total_amount),
        "principal_amount": str(row.principal_amount),
        "interest_amount": str(row.interest_amount),
        "insurance_amount": str(row.insurance_amount),
        "remaining_after": str(row.remaining_after),
        "is_fee": row.is_fee,
    }
