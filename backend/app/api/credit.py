from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload

from app.core.dependencies import get_current_admin_user, get_db
from app.models.credit import (
    EarlyRepaymentMode,
    MortgageEvent,
    SavingsEvent,
    SavingsEventKind,
    SavingsProduct,
    SavingsProductStatus,
    SavingsProductType,
)
from app.models.user import User
from app.schemas.credit import (
    MortgageCalculatorIn,
    MortgagePaymentCreate,
    SavingsCalculatorIn,
    SavingsEventCreate,
    SavingsProductCreate,
)
from app.services.credit_ledger import apply_virtual_early, replay_mortgage, schedule_summary
from app.services.credit_overview import (
    build_overview,
    current_schedule_payload,
    history_payload,
    load_loan,
    original_schedule_payload,
)
from app.services.deposit_rates import DepositRatesError, get_deposit_rates
from app.services.mortgage_schedule import (
    ZERO,
    add_months,
    build_annuity_schedule,
    money,
    remaining_interest,
    solve_payment_for_term,
)
from app.services.savings_projection import snapshot_product

router = APIRouter(prefix="/admin/credit", tags=["admin-credit"])


@router.get("/overview")
def get_overview(
    early_mode: str = Query(EarlyRepaymentMode.reduce_term.value),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> dict[str, object]:
    if early_mode not in {
        EarlyRepaymentMode.reduce_term.value,
        EarlyRepaymentMode.reduce_payment.value,
    }:
        raise HTTPException(status_code=400, detail="Некорректный режим досрочки")
    return build_overview(db, early_mode=early_mode)


@router.get("/schedule")
def get_schedule(
    kind: str = Query("current"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> dict[str, object]:
    if kind == "original":
        return {"kind": kind, "items": original_schedule_payload(db)}
    if kind == "current":
        return {"kind": kind, "items": current_schedule_payload(db)}
    raise HTTPException(status_code=400, detail="kind должен быть original или current")


@router.get("/history")
def get_history(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> dict[str, object]:
    return {"items": history_payload(db)}


@router.get("/deposit-rates")
def list_deposit_rates(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> dict[str, object]:
    try:
        return get_deposit_rates(db)
    except DepositRatesError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/deposit-rates/refresh")
def refresh_deposit_rates(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> dict[str, object]:
    try:
        return get_deposit_rates(db, force_refresh=True)
    except DepositRatesError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/payments")
def create_payment(
    payload: MortgagePaymentCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> dict[str, object]:
    loan = load_loan(db)
    event = MortgageEvent(
        loan_id=loan.id,
        occurred_on=payload.occurred_on,
        kind=payload.kind,
        amount=payload.amount,
        early_mode=payload.early_mode,
        comment=payload.comment,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return {"id": event.id}


@router.delete("/payments/{event_id}")
def delete_payment(
    event_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> dict[str, object]:
    event = db.query(MortgageEvent).filter(MortgageEvent.id == event_id).first()
    if event is None:
        raise HTTPException(status_code=404, detail="Операция не найдена")
    db.delete(event)
    db.commit()
    return {"ok": True}


@router.post("/savings")
def create_savings_product(
    payload: SavingsProductCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> dict[str, object]:
    matures_on = None
    capitalization = payload.capitalization
    if payload.product_type == SavingsProductType.deposit.value:
        matures_on = add_months(payload.opened_on, payload.term_months or 0)
        if payload.capitalization == "at_maturity":
            capitalization = "at_maturity"
    product = SavingsProduct(
        name=payload.name,
        product_type=payload.product_type,
        annual_rate=payload.annual_rate,
        capitalization=capitalization,
        opened_on=payload.opened_on,
        term_months=payload.term_months,
        matures_on=matures_on,
        status=SavingsProductStatus.active.value,
    )
    db.add(product)
    db.flush()
    db.add(
        SavingsEvent(
            product_id=product.id,
            occurred_on=payload.opened_on,
            kind=SavingsEventKind.open.value,
            amount=payload.opening_amount,
            annual_rate=payload.annual_rate,
            comment=payload.comment,
        )
    )
    db.commit()
    db.refresh(product)
    return {"id": product.id}


@router.post("/savings/{product_id}/events")
def create_savings_event(
    product_id: int,
    payload: SavingsEventCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> dict[str, object]:
    product = _require_product(db, product_id)
    if product.status != SavingsProductStatus.active.value:
        raise HTTPException(status_code=400, detail="Продукт уже закрыт")
    snapshot = snapshot_product(product, product.events, payload.occurred_on)
    if payload.kind in {"withdraw", "transfer_out", "close"}:
        need = payload.amount if payload.kind != "close" else snapshot.cash_balance
        if payload.kind != "close" and payload.amount > snapshot.cash_balance:
            raise HTTPException(status_code=400, detail="Недостаточно средств на продукте")
        if payload.kind == "close":
            payload.amount = snapshot.cash_balance
    event = SavingsEvent(
        product_id=product.id,
        occurred_on=payload.occurred_on,
        kind=payload.kind,
        amount=payload.amount,
        annual_rate=payload.annual_rate,
        counterparty_product_id=payload.counterparty_product_id,
        comment=payload.comment,
    )
    db.add(event)
    if payload.kind == "rate_change" and payload.annual_rate is not None:
        product.annual_rate = payload.annual_rate
    if payload.kind == "renew" and product.term_months:
        base = product.matures_on or payload.occurred_on
        product.matures_on = add_months(base, product.term_months)
    if payload.kind == "close":
        product.status = SavingsProductStatus.closed.value
    if payload.kind == "transfer_out":
        target = _require_product(db, payload.counterparty_product_id or 0)
        if target.status != SavingsProductStatus.active.value:
            raise HTTPException(status_code=400, detail="Целевой продукт закрыт")
        db.add(
            SavingsEvent(
                product_id=target.id,
                occurred_on=payload.occurred_on,
                kind=SavingsEventKind.transfer_in.value,
                amount=payload.amount,
                counterparty_product_id=product.id,
                comment=payload.comment,
            )
        )
    db.commit()
    return {"id": event.id}


@router.post("/calculator/mortgage")
def calculate_mortgage(
    payload: MortgageCalculatorIn,
    _: User = Depends(get_current_admin_user),
) -> dict[str, object]:
    payment = payload.monthly_payment
    if payment is None:
        if payload.months is None:
            raise HTTPException(status_code=400, detail="Укажите платёж или срок")
        payment = solve_payment_for_term(
            principal=payload.principal,
            annual_rate_pct=payload.annual_rate,
            accrual_start=payload.issued_on,
            first_due=payload.first_payment_on,
            periods=payload.months,
        )
    rows = build_annuity_schedule(
        principal=payload.principal,
        annual_rate_pct=payload.annual_rate,
        monthly_payment=payment,
        accrual_start=payload.issued_on,
        first_due=payload.first_payment_on,
        interest_only_first=False,
    )
    result = {
        "monthly_payment": str(payment),
        "payments": len(rows),
        "ends_on": rows[-1].due_on.isoformat() if rows else None,
        "interest_total": str(remaining_interest(rows)),
        "schedule": [
            {
                "sequence_no": row.sequence_no,
                "due_on": row.due_on.isoformat(),
                "total_amount": str(row.total_amount),
                "principal_amount": str(row.principal_amount),
                "interest_amount": str(row.interest_amount),
                "remaining_after": str(row.remaining_after),
            }
            for row in rows[:24]
        ],
    }
    if payload.extra_amount:
        remaining = money(payload.principal - payload.extra_amount)
        if remaining < ZERO:
            remaining = ZERO
        extra_payment = payment
        first_due = payload.first_payment_on
        if payload.extra_mode == EarlyRepaymentMode.reduce_payment.value and payload.months:
            extra_payment = solve_payment_for_term(
                principal=remaining,
                annual_rate_pct=payload.annual_rate,
                accrual_start=payload.issued_on,
                first_due=first_due,
                periods=payload.months,
            )
        extra_rows = build_annuity_schedule(
            principal=remaining,
            annual_rate_pct=payload.annual_rate,
            monthly_payment=extra_payment,
            accrual_start=payload.issued_on,
            first_due=first_due,
        )
        result["after_extra"] = {
            "monthly_payment": str(extra_payment),
            "payments": len(extra_rows),
            "ends_on": extra_rows[-1].due_on.isoformat() if extra_rows else None,
            "interest_total": str(remaining_interest(extra_rows)),
        }
    return result


@router.post("/calculator/savings")
def calculate_savings(
    payload: SavingsCalculatorIn,
    _: User = Depends(get_current_admin_user),
) -> dict[str, object]:
    balance = money(payload.amount)
    points = []
    monthly_rate = payload.annual_rate / Decimal("100") / Decimal("12")
    for month in range(1, payload.months + 1):
        if payload.capitalization == "monthly":
            balance = money(balance * (Decimal("1") + monthly_rate) + payload.monthly_topup)
        else:
            balance = money(balance + payload.monthly_topup)
        points.append({"month": month, "balance": str(balance)})
    if payload.capitalization == "at_maturity":
        interest = money(
            payload.amount * (payload.annual_rate / Decimal("100")) * Decimal(payload.months) / Decimal("12")
        )
        balance = money(payload.amount + interest + payload.monthly_topup * payload.months)
        points[-1] = {"month": payload.months, "balance": str(balance)}
    return {
        "final_balance": str(balance),
        "points": points,
    }


def _require_product(db: Session, product_id: int) -> SavingsProduct:
    product = (
        db.query(SavingsProduct)
        .options(selectinload(SavingsProduct.events))
        .filter(SavingsProduct.id == product_id)
        .first()
    )
    if product is None:
        raise HTTPException(status_code=404, detail="Продукт не найден")
    return product
