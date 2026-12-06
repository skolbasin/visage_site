from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.models.site_visit import SiteVisit

VISITOR_A = "11111111-1111-4111-8111-111111111111"
VISITOR_B = "22222222-2222-4222-8222-222222222222"


def _visit(**overrides):
    payload = {
        "visitor_id": VISITOR_A,
        "landing_path": "/booking?promo=secret",
        "referrer": "https://l.instagram.com/reel/1?igsh=secret",
    }
    payload.update(overrides)
    return payload


def test_instagram_referrer_is_classified_and_query_is_dropped(client, admin_headers, db):
    response = client.post("/api/v1/visits", json=_visit())
    assert response.status_code == 204

    row = db.query(SiteVisit).one()
    assert row.source_key == "instagram"
    assert row.source_label == "Instagram"
    assert row.landing_path == "/booking"
    assert row.visitor_id == VISITOR_A

    summary = client.get("/api/v1/admin/visits/summary?period=all", headers=admin_headers)
    assert summary.status_code == 200
    body = summary.json()
    assert body["people"] == 1
    assert body["visits"] == 1
    assert body["sources"][0]["source_label"] == "Instagram"


def test_utm_wins_over_referrer(client, admin_headers, db):
    response = client.post(
        "/api/v1/visits",
        json=_visit(
            visitor_id=str(uuid4()),
            referrer="https://www.google.com/search?q=makeup",
            utm_source="Instagram",
            utm_medium="social",
            utm_campaign="stories",
        ),
    )
    assert response.status_code == 204

    row = db.query(SiteVisit).one()
    assert row.source_key == "utm:instagram:stories"
    assert row.source_label == "instagram · stories"
    assert "google" not in row.source_key


def test_same_visitor_is_deduped_for_thirty_minutes(client, admin_headers, db):
    assert client.post("/api/v1/visits", json=_visit()).status_code == 204
    assert client.post("/api/v1/visits", json=_visit(landing_path="/")).status_code == 204

    summary = client.get("/api/v1/admin/visits/summary?period=all", headers=admin_headers)
    assert summary.json()["visits"] == 1
    assert summary.json()["people"] == 1

    row = db.query(SiteVisit).one()
    row.created_at = datetime.now(timezone.utc) - timedelta(minutes=31)
    db.commit()

    assert client.post("/api/v1/visits", json=_visit(landing_path="/faq")).status_code == 204
    summary = client.get("/api/v1/admin/visits/summary?period=all", headers=admin_headers)
    assert summary.json()["visits"] == 2
    assert summary.json()["people"] == 1


def test_two_visitors_are_two_people(client, admin_headers):
    assert client.post("/api/v1/visits", json=_visit()).status_code == 204
    assert client.post(
        "/api/v1/visits",
        json=_visit(visitor_id=VISITOR_B, referrer=None, landing_path="/"),
    ).status_code == 204

    summary = client.get("/api/v1/admin/visits/summary?period=today", headers=admin_headers)
    body = summary.json()
    assert body["people"] == 2
    assert body["visits"] == 2
    labels = {item["source_label"] for item in body["sources"]}
    assert labels == {"Instagram", "Прямой заход"}


def test_summary_requires_admin(client, user_headers):
    response = client.get("/api/v1/admin/visits/summary", headers=user_headers)
    assert response.status_code == 403


def test_bot_is_not_stored(client, admin_headers, db):
    response = client.post(
        "/api/v1/visits",
        json=_visit(),
        headers={"User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1)"},
    )
    assert response.status_code == 204
    assert db.query(SiteVisit).count() == 0

    summary = client.get("/api/v1/admin/visits/summary?period=all", headers=admin_headers)
    assert summary.json()["people"] == 0


def test_own_site_referrer_is_direct(client, db):
    response = client.post(
        "/api/v1/visits",
        json=_visit(referrer="https://anastasia-romancha.ru/portfolio?from=menu"),
    )
    assert response.status_code == 204
    row = db.query(SiteVisit).one()
    assert row.source_key == "direct"
    assert row.source_label == "Прямой заход"
