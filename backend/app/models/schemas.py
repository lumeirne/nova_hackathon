"""
Pydantic schemas for API request / response serialisation.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional, List, Dict
from pydantic import BaseModel, Field


# ─────────────────────────── Shared / Common ───────────────────────────

class LocationSchema(BaseModel):
    lat: float
    lng: float
    address: Optional[str] = None


class ContactInfoSchema(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


class ActivityLogEntry(BaseModel):
    id: str
    action: str
    details: Optional[str] = None
    performed_by: str = "system"
    timestamp: datetime

    class Config:
        from_attributes = True


# ─────────────────────── Report Submission ─────────────────────────

class ReportSubmitResponse(BaseModel):
    ticket_number: str
    status: str  # "processing" | "completed"
    estimated_processing_time: float = 10.0


# ─────────────────────── Chat ─────────────────────────

class ChatRequest(BaseModel):
    session_id: str
    message: str
    context: Optional[Dict] = None  # images, location


class ChatResponse(BaseModel):
    reply: str
    next_step: str  # description | images | location | contact | submit
    collected_data: Dict = {}


# ─────────────────────── Issue Summaries & Details ─────────────────────────

class IssueSummary(BaseModel):
    id: str
    ticket_number: str
    title: str
    category: Optional[str] = None
    sub_category: Optional[str] = None
    priority: Optional[int] = None
    status: str = "open"
    department_name: Optional[str] = None
    location: Optional[LocationSchema] = None
    report_count: int = 1
    created_at: datetime
    sla_deadline: Optional[datetime] = None

    class Config:
        from_attributes = True


class AIAnalysis(BaseModel):
    category: Optional[str] = None
    sub_category: Optional[str] = None
    confidence: Optional[float] = None
    reasoning: Optional[str] = None


class DepartmentInfo(BaseModel):
    id: str
    name: str
    contact_email: Optional[str] = None

    class Config:
        from_attributes = True


class IssueDetail(BaseModel):
    id: str
    ticket_number: str
    title: str
    description: str
    category: Optional[str] = None
    sub_category: Optional[str] = None
    priority: Optional[int] = None
    priority_reasoning: Optional[str] = None
    status: str = "open"
    location: Optional[LocationSchema] = None
    images: List[str] = []
    ai_analysis: Optional[AIAnalysis] = None
    department: Optional[DepartmentInfo] = None
    sla_deadline: Optional[datetime] = None
    report_count: int = 1
    duplicate_of_id: Optional[str] = None
    contact_info: Optional[ContactInfoSchema] = None
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None
    activity_log: List[ActivityLogEntry] = []

    class Config:
        from_attributes = True


class IssueListResponse(BaseModel):
    issues: List[IssueSummary]
    pagination: Dict  # page, pageSize, totalCount, totalPages


# ─────────────────────── Status Update ─────────────────────────

class StatusUpdateRequest(BaseModel):
    status: str  # open | in-progress | resolved
    notes: Optional[str] = None
    performed_by: str = "coordinator"


class StatusUpdateResponse(BaseModel):
    id: str
    status: str
    updated_at: datetime
    activity_log_entry: ActivityLogEntry


# ─────────────────────── Dashboard ─────────────────────────

class DashboardStats(BaseModel):
    total: int
    open: int
    in_progress: int
    resolved: int
    avg_resolution_time_hours: float
    last_updated: datetime


class CategoryDistribution(BaseModel):
    category: str
    count: int
    percentage: float


class PriorityDistribution(BaseModel):
    priority: int
    count: int


class TrendPoint(BaseModel):
    date: str
    count: int


class HeatmapPoint(BaseModel):
    lat: float
    lng: float
    intensity: int


class DepartmentPerformance(BaseModel):
    id: str
    name: str
    assigned_count: int
    resolved_count: int
    resolution_rate: float
    avg_resolution_time_hours: float


# ─────────────────────── Department ─────────────────────────

class DepartmentSchema(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    contact_email: Optional[str] = None
    categories: List[str] = []

    class Config:
        from_attributes = True
