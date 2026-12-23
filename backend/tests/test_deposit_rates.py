import json
from datetime import datetime, timedelta, timezone

from app.models.credit import DepositRateSnapshot
from app.services.deposit_rates import parse_bank_offers


def _page(rows):
    payload = {
        "defaultOffersResults": {
            "results": [{"deposit_result_rows": rows}],
        }
    }
    encoded = json.dumps(payload, ensure_ascii=False).replace('"', "&quot;")
    return '<div data-module-options="{payload}"></div>'.format(payload=encoded)


def test_parse_bank_offers_extracts_rate_term_and_conditions():
    html = _page(
        [
            {
                "bank_name": "Сбербанк",
                "product_name": "Выгодный старт +",
                "product_url": "/products/deposits/deposit/1/",
                "currency_code": "RUB",
                "rate_max": 19,
                "period_from": 91,
                "period_to": 91,
                "is_saving_account": False,
                "is_new_client": True,
                "new_client_comment": "Подойдет, если не было никаких продуктов в этом банке",
                "is_new_money": False,
                "is_for_bank_client": False,
                "rate_comment_html": None,
            },
            {
                "bank_name": "Сбербанк",
                "product_name": "Накопительный счёт",
                "product_url": "/products/deposits/deposit/2/",
                "currency_code": "RUB",
                "rate_max": 14.5,
                "period_from": 30,
                "period_to": 61,
                "is_saving_account": True,
                "is_new_client": False,
                "is_new_money": False,
                "is_for_bank_client": False,
                "rate_comment_html": "ставка 14,5% действует первые 2 месяца",
            },
        ]
    )
    offers = parse_bank_offers(html, "sberbank", "Сбербанк", "https://www.banki.ru/products/deposits/sberbank/")
    assert offers[0].product_name == "Выгодный старт +"
    assert offers[0].rate == "19"
    assert offers[0].term == "3 месяца"
    assert offers[0].product_type == "deposit"
    assert "новых клиентов" in offers[0].conditions[0] or "не было никаких продуктов" in offers[0].conditions[0]
    assert offers[1].product_type == "savings"
    assert offers[1].term == "1 месяц – 2 месяца"
    assert any("первые 2 месяца" in item for item in offers[1].conditions)


def test_deposit_rates_requires_admin(client, user_headers):
    response = client.get("/api/v1/admin/credit/deposit-rates", headers=user_headers)
    assert response.status_code == 403


def test_deposit_rates_returns_cached_snapshot(client, admin_headers, db, monkeypatch):
    payload = {
        "source": "banki.ru",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "banks": [
            {
                "code": "vtb",
                "name": "ВТБ",
                "source_url": "https://www.banki.ru/products/deposits/vtb/",
                "offers": [
                    {
                        "bank_code": "vtb",
                        "bank_name": "ВТБ",
                        "product_name": "Выгодное начало",
                        "product_type": "deposit",
                        "rate": "20",
                        "term": "2 месяца",
                        "conditions": ["Только для новых клиентов"],
                        "source_url": "https://www.banki.ru/products/deposits/vtb/",
                    }
                ],
            }
        ],
    }
    db.add(
        DepositRateSnapshot(
            fetched_at=datetime.now(timezone.utc),
            source="banki.ru",
            payload_json=json.dumps(payload, ensure_ascii=False),
        )
    )
    db.commit()

    def fail_fetch():
        raise AssertionError("cache should be used")

    monkeypatch.setattr("app.services.deposit_rates.fetch_deposit_rates", fail_fetch)
    response = client.get("/api/v1/admin/credit/deposit-rates", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["banks"][0]["offers"][0]["rate"] == "20"
    assert data["stale"] is False


def test_deposit_rates_refresh_fetches_source(client, admin_headers, db, monkeypatch):
    db.add(
        DepositRateSnapshot(
            fetched_at=datetime.now(timezone.utc) - timedelta(hours=12),
            source="banki.ru",
            payload_json=json.dumps({"banks": []}),
        )
    )
    db.commit()

    def fake_fetch():
        return {
            "source": "banki.ru",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "banks": [{"code": "tbank", "name": "Т-Банк", "offers": []}],
        }

    monkeypatch.setattr("app.services.deposit_rates.fetch_deposit_rates", fake_fetch)
    response = client.post("/api/v1/admin/credit/deposit-rates/refresh", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["banks"][0]["name"] == "Т-Банк"
