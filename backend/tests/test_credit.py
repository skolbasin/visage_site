from decimal import Decimal

from app.models.credit import MortgageScheduleItem
from app.services.credit_seed import ensure_mortgage_seed
from app.services.mortgage_schedule import original_vtb_schedule


def test_original_schedule_matches_vtb_pdf():
    rows = original_vtb_schedule()
    by_seq = {row.sequence_no: row for row in rows}
    assert by_seq[1].interest_amount == Decimal("3560.07")
    assert by_seq[2].interest_amount == Decimal("27590.52")
    assert by_seq[2].principal_amount == Decimal("8612.88")
    assert by_seq[2].remaining_after == Decimal("7053476.12")
    assert by_seq[16].interest_amount == Decimal("25265.38")
    assert by_seq[361].total_amount == Decimal("35736.24")
    assert by_seq[361].remaining_after == Decimal("0.00")
    assert by_seq[12].insurance_amount == Decimal("59856.35")


def test_credit_overview_requires_admin(client, user_headers):
    response = client.get("/api/v1/admin/credit/overview", headers=user_headers)
    assert response.status_code == 403


def test_credit_overview_seeds_loan(client, admin_headers, db):
    response = client.get("/api/v1/admin/credit/overview", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["loan"]["contract_number"] == "И634/1190-0000613"
    assert data["baseline"]["remaining"] == "7062089.00"
    assert data["early_from_savings"]["available"] is False
    items = db.query(MortgageScheduleItem).count()
    assert items == 362


def test_scheduled_payment_and_early_modes(client, admin_headers, db):
    ensure_mortgage_seed(db)
    paid = client.post(
        "/api/v1/admin/credit/payments",
        headers=admin_headers,
        json={
            "occurred_on": "2026-12-25",
            "kind": "scheduled",
            "amount": "3560.07",
        },
    )
    assert paid.status_code == 200
    overview = client.get("/api/v1/admin/credit/overview", headers=admin_headers).json()
    assert overview["baseline"]["remaining"] == "7062089.00"

    product = client.post(
        "/api/v1/admin/credit/savings",
        headers=admin_headers,
        json={
            "name": "Накопительный",
            "product_type": "savings",
            "annual_rate": "12",
            "opened_on": "2026-12-21",
            "opening_amount": "200000",
        },
    )
    assert product.status_code == 200
    term = client.get(
        "/api/v1/admin/credit/overview",
        headers=admin_headers,
        params={"early_mode": "reduce_term"},
    ).json()
    payment = client.get(
        "/api/v1/admin/credit/overview",
        headers=admin_headers,
        params={"early_mode": "reduce_payment"},
    ).json()
    assert term["early_from_savings"]["available"] is True
    assert payment["early_from_savings"]["available"] is True
    assert int(term["early_from_savings"]["payments_left"]) <= int(
        term["baseline"]["payments_left"]
    )
    assert Decimal(payment["early_from_savings"]["monthly_payment"]) <= Decimal(
        payment["baseline"]["monthly_payment"]
    )
    assert payment["early_from_savings"]["ends_on"] > "2030-01-01"
    assert int(payment["early_from_savings"]["payments_left"]) > 12


def test_savings_transfer_and_history(client, admin_headers):
    first = client.post(
        "/api/v1/admin/credit/savings",
        headers=admin_headers,
        json={
            "name": "Вклад 10%",
            "product_type": "deposit",
            "annual_rate": "10",
            "capitalization": "at_maturity",
            "opened_on": "2026-12-01",
            "term_months": 12,
            "opening_amount": "150000",
        },
    )
    second = client.post(
        "/api/v1/admin/credit/savings",
        headers=admin_headers,
        json={
            "name": "Накопительный 12%",
            "product_type": "savings",
            "annual_rate": "12",
            "opened_on": "2026-12-10",
            "opening_amount": "10000",
        },
    )
    assert first.status_code == 200
    assert second.status_code == 200
    transfer = client.post(
        "/api/v1/admin/credit/savings/{id}/events".format(id=first.json()["id"]),
        headers=admin_headers,
        json={
            "occurred_on": "2026-12-20",
            "kind": "transfer_out",
            "amount": "20000",
            "counterparty_product_id": second.json()["id"],
        },
    )
    assert transfer.status_code == 200
    history = client.get("/api/v1/admin/credit/history", headers=admin_headers)
    assert history.status_code == 200
    kinds = {item["kind"] for item in history.json()["items"]}
    assert "transfer_out" in kinds
    assert "transfer_in" in kinds


def test_mortgage_calculator(client, admin_headers):
    response = client.post(
        "/api/v1/admin/credit/calculator/mortgage",
        headers=admin_headers,
        json={
            "principal": "1000000",
            "annual_rate": "4.6",
            "months": 12,
            "issued_on": "2026-12-21",
            "first_payment_on": "2027-01-25",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["payments"] <= 13
    assert Decimal(data["monthly_payment"]) > 0
