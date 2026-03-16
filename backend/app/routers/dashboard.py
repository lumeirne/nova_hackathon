"""
Dashboard statistics endpoints — aggregate metrics for the coordinator dashboard.
"""

import json
import math
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, case
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.database_models import Issue, Department
from app.models.schemas import (
    DashboardStats, CategoryDistribution, PriorityDistribution,
    TrendPoint, HeatmapPoint, DepartmentPerformance,
)

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=DashboardStats)
def get_stats(db: Session = Depends(get_db)):
    """Overall system statistics."""
    total = db.query(func.count(Issue.id)).scalar() or 0
    open_count = db.query(func.count(Issue.id)).filter(Issue.status == "open").scalar() or 0
    in_progress = db.query(func.count(Issue.id)).filter(Issue.status == "in-progress").scalar() or 0
    resolved = db.query(func.count(Issue.id)).filter(Issue.status == "resolved").scalar() or 0

    # Average resolution time (hours)
    avg_hours = 0.0
    resolved_issues = db.query(Issue).filter(
        Issue.status == "resolved",
        Issue.resolved_at.isnot(None),
    ).all()

    if resolved_issues:
        total_hours = 0
        for issue in resolved_issues:
            delta = issue.resolved_at - issue.created_at
            total_hours += delta.total_seconds() / 3600
        avg_hours = total_hours / len(resolved_issues)

    return DashboardStats(
        total=total,
        open=open_count,
        in_progress=in_progress,
        resolved=resolved,
        avg_resolution_time_hours=round(avg_hours, 1),
        last_updated=datetime.now(timezone.utc),
    )


@router.get("/by-category")
def get_by_category(db: Session = Depends(get_db)):
    """Issue distribution by category."""
    total = db.query(func.count(Issue.id)).scalar() or 1

    results = (
        db.query(Issue.category, func.count(Issue.id).label("count"))
        .group_by(Issue.category)
        .all()
    )

    data = [
        CategoryDistribution(
            category=row.category or "uncategorized",
            count=row.count,
            percentage=round((row.count / total) * 100, 1),
        )
        for row in results
    ]

    return {"data": data}


@router.get("/by-priority")
def get_by_priority(db: Session = Depends(get_db)):
    """Issue distribution by priority level."""
    results = (
        db.query(Issue.priority, func.count(Issue.id).label("count"))
        .filter(Issue.priority.isnot(None))
        .group_by(Issue.priority)
        .order_by(Issue.priority)
        .all()
    )

    data = [
        PriorityDistribution(priority=row.priority, count=row.count)
        for row in results
    ]

    return {"data": data}


@router.get("/trend")
def get_trend(
    period: Optional[str] = Query("week"),
    db: Session = Depends(get_db),
):
    """Time-series submission data."""
    now = datetime.now(timezone.utc)

    if period == "day":
        days_back = 24  # 24 hours
        date_fmt = "%Y-%m-%dT%H:00"
    elif period == "month":
        days_back = 30
        date_fmt = "%Y-%m-%d"
    else:  # week
        days_back = 7
        date_fmt = "%Y-%m-%d"

    start_date = now - timedelta(days=days_back)

    issues = (
        db.query(Issue)
        .filter(Issue.created_at >= start_date)
        .all()
    )

    # Group by date
    counts = {}
    for issue in issues:
        key = issue.created_at.strftime(date_fmt)
        counts[key] = counts.get(key, 0) + 1

    # Fill gaps
    data = [TrendPoint(date=k, count=v) for k, v in sorted(counts.items())]

    return {"data": data}


@router.get("/heatmap")
def get_heatmap(db: Session = Depends(get_db)):
    """Geographic density data for heatmap visualization."""
    issues = (
        db.query(Issue.latitude, Issue.longitude)
        .filter(Issue.latitude.isnot(None), Issue.longitude.isnot(None))
        .all()
    )

    # Simple grid-based aggregation
    grid = {}
    for issue in issues:
        # Round to ~100m grid
        key = (round(issue.latitude, 3), round(issue.longitude, 3))
        grid[key] = grid.get(key, 0) + 1

    data = [
        HeatmapPoint(lat=lat, lng=lng, intensity=count)
        for (lat, lng), count in grid.items()
    ]

    return {"data": data}


@router.get("/departments")
def get_department_performance(db: Session = Depends(get_db)):
    """Department performance metrics."""
    departments = db.query(Department).all()

    result = []
    for dept in departments:
        assigned = db.query(func.count(Issue.id)).filter(Issue.department_id == dept.id).scalar() or 0
        resolved = db.query(func.count(Issue.id)).filter(
            Issue.department_id == dept.id, Issue.status == "resolved"
        ).scalar() or 0

        resolution_rate = (resolved / assigned * 100) if assigned > 0 else 0.0

        # Average resolution time for this department
        avg_hours = 0.0
        resolved_issues = db.query(Issue).filter(
            Issue.department_id == dept.id,
            Issue.status == "resolved",
            Issue.resolved_at.isnot(None),
        ).all()

        if resolved_issues:
            total_hours = sum(
                (i.resolved_at - i.created_at).total_seconds() / 3600
                for i in resolved_issues
            )
            avg_hours = total_hours / len(resolved_issues)

        result.append(DepartmentPerformance(
            id=dept.id,
            name=dept.name,
            assigned_count=assigned,
            resolved_count=resolved,
            resolution_rate=round(resolution_rate, 1),
            avg_resolution_time_hours=round(avg_hours, 1),
        ))

    return {"departments": result}
