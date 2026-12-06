from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class VisitCreate(BaseModel):
    visitor_id: str
    landing_path: str = "/"
    referrer: Optional[str] = Field(None, max_length=2000)
    utm_source: Optional[str] = Field(None, max_length=200)
    utm_medium: Optional[str] = Field(None, max_length=200)
    utm_campaign: Optional[str] = Field(None, max_length=200)

    @field_validator("visitor_id")
    @classmethod
    def _normalize_visitor_id(cls, value: str) -> str:
        try:
            parsed = UUID(value)
        except ValueError as exc:
            raise ValueError("visitor_id must be a UUID") from exc
        return str(parsed)


class VisitSourceStat(BaseModel):
    source_key: str
    source_label: str
    people: int
    visits: int


class VisitSummary(BaseModel):
    period: str
    people: int
    visits: int
    sources: List[VisitSourceStat]
