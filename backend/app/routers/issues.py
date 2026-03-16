"""
Issue management endpoints — CRUD operations on issues.
"""

import json
import math
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc, asc

from app.database import get_db
from app.models.database_models import Issue, IssueUpdate, Department
from app.models.schemas import (
    IssueSummary, IssueDetail, IssueListResponse,
    StatusUpdateRequest, StatusUpdateResponse,
    ActivityLogEntry, AIAnalysis, DepartmentInfo,
    LocationSchema, ContactInfoSchema,
)

router = APIRouter(prefix="/api", tags=["issues"])


@router.get("/issues", response_model=IssueListResponse)
def list_issues(
    category: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),       # e.g. "8-10"
    status: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None, alias="dateFrom"),
    date_to: Optional[str] = Query(None, alias="dateTo"),
    search: Optional[str] = Query(None),
    sort_by: Optional[str] = Query("createdAt", alias="sortBy"),
    sort_order: Optional[str] = Query("desc", alias="sortOrder"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100, alias="pageSize"),
    include_location: bool = Query(False, alias="includeLocation"),
    db: Session = Depends(get_db),
):
    """List issues with flexible filtering, sorting, and pagination."""
    query = db.query(Issue).options(joinedload(Issue.department))

    # Filters
    if category:
        query = query.filter(Issue.category == category)

    if priority:
        if "-" in priority:
            low, high = priority.split("-")
            query = query.filter(Issue.priority >= int(low), Issue.priority <= int(high))
        else:
            query = query.filter(Issue.priority == int(priority))

    if status:
        query = query.filter(Issue.status == status)

    if department:
        query = query.filter(Issue.department_id == department)

    if date_from:
        query = query.filter(Issue.created_at >= datetime.fromisoformat(date_from))

    if date_to:
        query = query.filter(Issue.created_at <= datetime.fromisoformat(date_to))

    if search:
        query = query.filter(
            Issue.title.ilike(f"%{search}%") | Issue.description.ilike(f"%{search}%")
        )

    # Total count
    total_count = query.count()
    total_pages = math.ceil(total_count / page_size) if page_size else 1

    # Sorting
    sort_map = {
        "ticketNumber": Issue.ticket_number,
        "priority": Issue.priority,
        "createdAt": Issue.created_at,
        "status": Issue.status,
    }
    sort_col = sort_map.get(sort_by, Issue.created_at)
    if sort_order == "asc":
        query = query.order_by(asc(sort_col))
    else:
        query = query.order_by(desc(sort_col))

    # Pagination
    issues = query.offset((page - 1) * page_size).limit(page_size).all()

    # Build response
    summaries = []
    for issue in issues:
        loc = None
        if include_location and issue.latitude and issue.longitude:
            loc = LocationSchema(lat=issue.latitude, lng=issue.longitude, address=issue.address)

        summaries.append(IssueSummary(
            id=issue.id,
            ticket_number=issue.ticket_number,
            title=issue.title,
            category=issue.category,
            sub_category=issue.sub_category,
            priority=issue.priority,
            status=issue.status,
            department_name=issue.department.name if issue.department else None,
            location=loc,
            report_count=issue.report_count or 1,
            created_at=issue.created_at,
            sla_deadline=issue.sla_deadline,
        ))

    return IssueListResponse(
        issues=summaries,
        pagination={
            "page": page,
            "pageSize": page_size,
            "totalCount": total_count,
            "totalPages": total_pages,
        },
    )


@router.get("/issues/{issue_id}", response_model=IssueDetail)
def get_issue(issue_id: str, db: Session = Depends(get_db)):
    """Get detailed information for a single issue."""
    issue = (
        db.query(Issue)
        .options(joinedload(Issue.department), joinedload(Issue.updates))
        .filter(Issue.id == issue_id)
        .first()
    )
    if not issue:
        raise HTTPException(404, detail={"error": "Issue not found", "issueId": issue_id})

    images = json.loads(issue.images) if issue.images else []

    location = None
    if issue.latitude and issue.longitude:
        location = LocationSchema(lat=issue.latitude, lng=issue.longitude, address=issue.address)

    ai_analysis = AIAnalysis(
        category=issue.category,
        sub_category=issue.sub_category,
        confidence=issue.ai_confidence,
        reasoning=issue.ai_reasoning,
    )

    dept_info = None
    if issue.department:
        dept_info = DepartmentInfo(
            id=issue.department.id,
            name=issue.department.name,
            contact_email=issue.department.contact_email,
        )

    contact = None
    if issue.reporter_name or issue.reporter_email or issue.reporter_phone:
        contact = ContactInfoSchema(
            name=issue.reporter_name,
            email=issue.reporter_email,
            phone=issue.reporter_phone,
        )

    activity_log = [
        ActivityLogEntry(
            id=u.id,
            action=u.action,
            details=u.details,
            performed_by=u.performed_by,
            timestamp=u.created_at,
        )
        for u in (issue.updates or [])
    ]

    return IssueDetail(
        id=issue.id,
        ticket_number=issue.ticket_number,
        title=issue.title,
        description=issue.description,
        category=issue.category,
        sub_category=issue.sub_category,
        priority=issue.priority,
        priority_reasoning=issue.priority_reasoning,
        status=issue.status,
        location=location,
        images=images,
        ai_analysis=ai_analysis,
        department=dept_info,
        sla_deadline=issue.sla_deadline,
        report_count=issue.report_count or 1,
        duplicate_of_id=issue.duplicate_of_id,
        contact_info=contact,
        created_at=issue.created_at,
        updated_at=issue.updated_at,
        resolved_at=issue.resolved_at,
        activity_log=activity_log,
    )


@router.patch("/issues/{issue_id}/status", response_model=StatusUpdateResponse)
def update_issue_status(
    issue_id: str,
    request: StatusUpdateRequest,
    db: Session = Depends(get_db),
):
    """Update the status of an issue and log the change."""
    issue = db.query(Issue).filter(Issue.id == issue_id).first()
    if not issue:
        raise HTTPException(404, detail={"error": "Issue not found", "issueId": issue_id})

    valid_statuses = {"open", "in-progress", "resolved"}
    if request.status not in valid_statuses:
        raise HTTPException(400, detail={
            "error": "Invalid status",
            "details": f"Status must be one of: {', '.join(valid_statuses)}"
        })

    old_status = issue.status
    issue.status = request.status
    issue.updated_at = datetime.now(timezone.utc)

    if request.status == "resolved":
        issue.resolved_at = datetime.now(timezone.utc)

    # Log the change
    log_entry = IssueUpdate(
        issue_id=issue.id,
        action="status_change",
        details=request.notes or f"Status changed from {old_status} to {request.status}",
        previous_value=old_status,
        new_value=request.status,
        performed_by=request.performed_by,
    )
    db.add(log_entry)
    db.commit()
    db.refresh(log_entry)

    return StatusUpdateResponse(
        id=issue.id,
        status=issue.status,
        updated_at=issue.updated_at,
        activity_log_entry=ActivityLogEntry(
            id=log_entry.id,
            action=log_entry.action,
            details=log_entry.details,
            performed_by=log_entry.performed_by,
            timestamp=log_entry.created_at,
        ),
    )
