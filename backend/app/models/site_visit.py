from sqlalchemy import Column, DateTime, Index, Integer, String
from sqlalchemy.sql import func

from app.db.base_class import Base


class SiteVisit(Base):
    __tablename__ = "site_visits"

    id = Column(Integer, primary_key=True, index=True)
    visitor_id = Column(String(36), nullable=False)
    source_key = Column(String(128), nullable=False)
    source_label = Column(String(160), nullable=False)
    landing_path = Column(String(200), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        Index("ix_site_visits_visitor_created", "visitor_id", "created_at"),
        Index("ix_site_visits_created_at", "created_at"),
    )
