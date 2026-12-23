from __future__ import annotations

import html
import json
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Dict, List, Optional, Sequence

import httpx
from sqlalchemy.orm import Session

from app.models.credit import DepositRateSnapshot
from app.services.moscow_time import moscow_now

logger = logging.getLogger(__name__)

SOURCE_NAME = "banki.ru"
CACHE_TTL = timedelta(hours=6)
REQUEST_TIMEOUT = 20.0
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)
OFFERS_PER_BANK = 2
MODULE_OPTIONS_RE = re.compile(r'data-module-options="([^"]{50,})"')
TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")

BANKS = (
    {"code": "sberbank", "name": "Сбербанк", "url": "https://www.banki.ru/products/deposits/sberbank/"},
    {"code": "vtb", "name": "ВТБ", "url": "https://www.banki.ru/products/deposits/vtb/"},
    {"code": "tbank", "name": "Т-Банк", "url": "https://www.banki.ru/products/deposits/tcs/"},
)


class DepositRatesError(Exception):
    pass


@dataclass(frozen=True)
class DepositOffer:
    bank_code: str
    bank_name: str
    product_name: str
    product_type: str
    rate: str
    term: str
    conditions: List[str]
    source_url: str


def get_deposit_rates(db: Session, force_refresh: bool = False) -> Dict[str, object]:
    cached = _latest_snapshot(db)
    if cached is not None and not force_refresh and not _is_stale(cached.fetched_at):
        return _snapshot_payload(cached, stale=False)
    try:
        payload = fetch_deposit_rates()
    except (DepositRatesError, httpx.HTTPError) as exc:
        logger.warning("не удалось обновить ставки вкладов: %s", exc)
        if cached is None:
            raise DepositRatesError("Не удалось получить ставки банков") from exc
        return _snapshot_payload(cached, stale=True)
    snapshot = _store_snapshot(db, payload)
    return _snapshot_payload(snapshot, stale=False)


def fetch_deposit_rates() -> Dict[str, object]:
    banks: List[Dict[str, object]] = []
    with httpx.Client(timeout=REQUEST_TIMEOUT, headers=_headers(), follow_redirects=True) as client:
        for bank in BANKS:
            html_text = _download(client, bank["url"])
            offers = parse_bank_offers(html_text, bank["code"], bank["name"], bank["url"])
            if not offers:
                raise DepositRatesError("пустой список вкладов: {name}".format(name=bank["name"]))
            banks.append(
                {
                    "code": bank["code"],
                    "name": bank["name"],
                    "source_url": bank["url"],
                    "offers": [_offer_dict(item) for item in offers[:OFFERS_PER_BANK]],
                }
            )
    return {
        "source": SOURCE_NAME,
        "fetched_at": moscow_now().isoformat(),
        "banks": banks,
    }


def parse_bank_offers(
    html_text: str,
    bank_code: str,
    bank_name: str,
    source_url: str,
) -> List[DepositOffer]:
    rows = _extract_offer_rows(html_text)
    offers = [
        _row_to_offer(row, bank_code, bank_name, source_url)
        for row in rows
        if _is_rub_offer(row)
    ]
    offers.sort(key=lambda item: Decimal(item.rate), reverse=True)
    return offers


def _download(client: httpx.Client, url: str) -> str:
    response = client.get(url)
    response.raise_for_status()
    return response.text


def _headers() -> Dict[str, str]:
    return {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "ru-RU,ru;q=0.9",
    }


def _extract_offer_rows(html_text: str) -> List[Dict[str, object]]:
    for raw in MODULE_OPTIONS_RE.findall(html_text):
        text = html.unescape(raw)
        if "defaultOffersResults" not in text:
            continue
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            raise DepositRatesError("не удалось разобрать каталог вкладов") from exc
        results = payload.get("defaultOffersResults", {}).get("results", [])
        rows: List[Dict[str, object]] = []
        for group in results:
            if not isinstance(group, dict):
                continue
            for row in group.get("deposit_result_rows") or []:
                if isinstance(row, dict):
                    rows.append(row)
        return rows
    raise DepositRatesError("на странице нет каталога вкладов")


def _row_to_offer(
    row: Dict[str, object],
    bank_code: str,
    bank_name: str,
    source_url: str,
) -> DepositOffer:
    product_url = str(row.get("product_url") or "")
    if product_url.startswith("/"):
        product_url = "https://www.banki.ru{path}".format(path=product_url)
    return DepositOffer(
        bank_code=bank_code,
        bank_name=str(row.get("bank_name") or bank_name),
        product_name=str(row.get("product_name") or "Вклад"),
        product_type="savings" if row.get("is_saving_account") else "deposit",
        rate=_rate_text(row.get("rate_max") or row.get("efficient_rate")),
        term=_term_text(row),
        conditions=_conditions(row),
        source_url=product_url or source_url,
    )


def _is_rub_offer(row: Dict[str, object]) -> bool:
    currency = str(row.get("currency_code") or "RUB").upper()
    return currency in {"RUB", "RUR", ""}


def _rate_text(value: object) -> str:
    try:
        rate = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise DepositRatesError("некорректная ставка вклада") from exc
    return format(rate.quantize(Decimal("0.01")), "f").rstrip("0").rstrip(".")


def _term_text(row: Dict[str, object]) -> str:
    period_from = _as_int(row.get("period_from"))
    period_to = _as_int(row.get("period_to"))
    is_savings = bool(row.get("is_saving_account"))
    if is_savings and period_to is None:
        return "бессрочно"
    if period_from is None and period_to is None:
        return "срок не указан"
    if period_from is not None and period_to is not None and period_from != period_to:
        return "{start} – {end}".format(
            start=_days_label(period_from),
            end=_days_label(period_to),
        )
    days = period_to if period_to is not None else period_from
    return _days_label(days or 0)


def _days_label(days: int) -> str:
    months = {
        30: "1 месяц",
        31: "1 месяц",
        61: "2 месяца",
        62: "2 месяца",
        91: "3 месяца",
        92: "3 месяца",
        181: "6 месяцев",
        182: "6 месяцев",
        184: "6 месяцев",
        365: "1 год",
        366: "1 год",
        367: "1 год",
        370: "1 год",
        730: "2 года",
        732: "2 года",
        1095: "3 года",
        1097: "3 года",
    }
    if days in months:
        return months[days]
    return "{days} дн.".format(days=days)


def _conditions(row: Dict[str, object]) -> List[str]:
    items: List[str] = []
    if row.get("is_new_client"):
        items.append(_clean_text(row.get("new_client_comment")) or "Только для новых клиентов")
    if row.get("is_new_money"):
        items.append(_clean_text(row.get("new_money_comment")) or "Только для новых денег")
    if row.get("is_for_bank_client"):
        items.append("Только для клиентов банка")
    for key in (
        "rate_comment_html",
        "savings_account_comment",
        "special_conditions",
        "detailed_conditions",
    ):
        text = _clean_text(row.get(key))
        if text:
            items.append(text)
    return _unique_trimmed(items)


def _clean_text(value: object) -> str:
    if value is None:
        return ""
    text = TAG_RE.sub(" ", html.unescape(str(value)))
    return SPACE_RE.sub(" ", text).strip()


def _unique_trimmed(items: Sequence[str], limit: int = 240) -> List[str]:
    seen = set()
    result: List[str] = []
    for item in items:
        text = item.strip()
        if not text:
            continue
        key = text.lower()
        if key in seen:
            continue
        seen.add(key)
        if len(text) > limit:
            text = text[: limit - 1].rstrip() + "…"
        result.append(text)
    return result


def _as_int(value: object) -> Optional[int]:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _offer_dict(offer: DepositOffer) -> Dict[str, object]:
    return {
        "bank_code": offer.bank_code,
        "bank_name": offer.bank_name,
        "product_name": offer.product_name,
        "product_type": offer.product_type,
        "rate": offer.rate,
        "term": offer.term,
        "conditions": offer.conditions,
        "source_url": offer.source_url,
    }


def _latest_snapshot(db: Session) -> Optional[DepositRateSnapshot]:
    return (
        db.query(DepositRateSnapshot)
        .order_by(DepositRateSnapshot.fetched_at.desc(), DepositRateSnapshot.id.desc())
        .first()
    )


def _is_stale(fetched_at: datetime) -> bool:
    current = datetime.now(timezone.utc)
    stamp = fetched_at if fetched_at.tzinfo is not None else fetched_at.replace(tzinfo=timezone.utc)
    return current - stamp > CACHE_TTL


def _store_snapshot(db: Session, payload: Dict[str, object]) -> DepositRateSnapshot:
    snapshot = DepositRateSnapshot(
        fetched_at=datetime.now(timezone.utc),
        source=SOURCE_NAME,
        payload_json=json.dumps(payload, ensure_ascii=False),
    )
    db.add(snapshot)
    db.commit()
    db.refresh(snapshot)
    return snapshot


def _snapshot_payload(snapshot: DepositRateSnapshot, stale: bool) -> Dict[str, object]:
    payload = json.loads(snapshot.payload_json)
    fetched_at = snapshot.fetched_at
    if fetched_at.tzinfo is None:
        fetched_at = fetched_at.replace(tzinfo=timezone.utc)
    payload["fetched_at"] = fetched_at.isoformat()
    payload["stale"] = stale
    payload["source"] = snapshot.source
    return payload
