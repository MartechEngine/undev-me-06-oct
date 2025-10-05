from __future__ import annotations

from typing import List, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.models.gsc_performance import GSCPerformance

def get_top_keywords(
    db: Session, *, project_id: int, limit: int = 10, days: int = 28
) -> List[Any]:
    """
    Get top keywords for a project based on clicks in the last N days.
    """
    # Define the date range
    from datetime import datetime, timedelta

    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=days)

    # Define aggregations
    total_clicks = func.sum(GSCPerformance.clicks).label("total_clicks")
    total_impressions = func.sum(GSCPerformance.impressions).label("total_impressions")
    avg_ctr = func.avg(GSCPerformance.ctr).label("avg_ctr")
    avg_position = func.avg(GSCPerformance.position).label("avg_position")

    # Build the query
    query = (
        db.query(
            GSCPerformance.query,
            total_clicks,
            total_impressions,
            avg_ctr,
            avg_position,
        )
        .filter(
            GSCPerformance.project_id == project_id,
            GSCPerformance.date >= start_date,
            GSCPerformance.date <= end_date,
        )
        .group_by(GSCPerformance.query)
        .order_by(desc(total_clicks))
        .limit(limit)
    )

    return query.all()




