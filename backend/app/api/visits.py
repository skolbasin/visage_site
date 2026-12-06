from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import get_current_admin_user, get_db
from app.core.rate_limiting import limiter
from app.models.site_visit import SiteVisit
from app.schemas.site_visit import VisitCreate, VisitSourceStat, VisitSummary
from app.services.moscow_time import moscow_now
from app.services.visit_source import classify_source, clean_landing_path, is_bot

router = APIRouter(tags=["visits"])

_DEDUP_WINDOW = timedelta(minutes=30)
_PERIODS = {"today", "7d", "30d", "all"}


@router.post("/visits", status_code=204)
@limiter.limit(settings.RATE_LIMIT_VISITS)
def record_visit(
    request: Request,
    body: VisitCreate,
    db: Session = Depends(get_db),
) -> Response:
    if is_bot(request.headers.get("user-agent")):
        return Response(status_code=204)
    if _recent_visit(db, body.visitor_id):
        return Response(status_code=204)

    source_key, source_label = classify_source(
        body.referrer,
        body.utm_source,
        body.utm_campaign,
    )
    db.add(
        SiteVisit(
            visitor_id=body.visitor_id,
            source_key=source_key,
            source_label=source_label,
            landing_path=clean_landing_path(body.landing_path),
            created_at=datetime.now(timezone.utc),
        )
    )
    db.commit()
    return Response(status_code=204)


@router.get("/admin/visits/summary", response_model=VisitSummary)
def visit_summary(
    period: str = Query("30d"),
    db: Session = Depends(get_db),
    admin=Depends(get_current_admin_user),
) -> VisitSummary:
    if period not in _PERIODS:
        raise HTTPException(status_code=422, detail="Неизвестный период")
    start = _period_start(period)
    people = _count_people(db, start)
    visits = _count_visits(db, start)
    return VisitSummary(
        period=period,
        people=people,
        visits=visits,
        sources=_source_stats(db, start),
    )


def _recent_visit(db: Session, visitor_id: str) -> bool:
    cutoff = datetime.now(timezone.utc) - _DEDUP_WINDOW
    return (
        db.query(SiteVisit.id)
        .filter(SiteVisit.visitor_id == visitor_id, SiteVisit.created_at >= cutoff)
        .first()
        is not None
    )


def _period_start(period: str) -> Optional[datetime]:
    if period == "all":
        return None
    now = moscow_now()
    if period == "today":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        return start.astimezone(timezone.utc)
    days = 7 if period == "7d" else 30
    return (now - timedelta(days=days)).astimezone(timezone.utc)


def _count_people(db: Session, start: Optional[datetime]) -> int:
    query = db.query(func.count(func.distinct(SiteVisit.visitor_id)))
    if start is not None:
        query = query.filter(SiteVisit.created_at >= start)
    return int(query.scalar() or 0)


def _count_visits(db: Session, start: Optional[datetime]) -> int:
    query = db.query(func.count(SiteVisit.id))
    if start is not None:
        query = query.filter(SiteVisit.created_at >= start)
    return int(query.scalar() or 0)


def _source_stats(db: Session, start: Optional[datetime]) -> List[VisitSourceStat]:
    people = func.count(func.distinct(SiteVisit.visitor_id))
    visits = func.count(SiteVisit.id)
    query = db.query(SiteVisit.source_key, SiteVisit.source_label, people, visits)
    if start is not None:
        query = query.filter(SiteVisit.created_at >= start)
    rows = (
        query.group_by(SiteVisit.source_key, SiteVisit.source_label)
        .order_by(people.desc(), visits.desc(), SiteVisit.source_label.asc())
        .all()
    )
    return [
        VisitSourceStat(
            source_key=source_key,
            source_label=source_label,
            people=int(people_count),
            visits=int(visits_count),
        )
        for source_key, source_label, people_count, visits_count in rows
    ]
