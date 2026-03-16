"""
SQLAlchemy ORM models for the CityPulse system.

Tables:
  - issues          – Main issue reports
  - departments     – Municipal departments
  - issue_updates   – Activity log / audit trail
  - chat_messages   – Conversation history
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Text, Float, Integer, Boolean,
    DateTime, ForeignKey, Index,
)
from sqlalchemy.orm import relationship

from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ─────────────────────────────────────────────
# Departments
# ─────────────────────────────────────────────
class Department(Base):
    __tablename__ = "departments"

    id = Column(String(36), primary_key=True, default=_uuid)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    contact_email = Column(String(255), nullable=True)
    categories = Column(Text, nullable=True)  # JSON list of categories handled

    # Relationships
    issues = relationship("Issue", back_populates="department")

    def __repr__(self):
        return f"<Department {self.name}>"


# ─────────────────────────────────────────────
# Issues
# ─────────────────────────────────────────────
class Issue(Base):
    __tablename__ = "issues"

    # Primary Key
    id = Column(String(36), primary_key=True, default=_uuid)

    # Ticket Information
    ticket_number = Column(String(20), unique=True, nullable=False, index=True)

    # Reporter Information
    reporter_name = Column(String(255), nullable=True)
    reporter_email = Column(String(255), nullable=True)
    reporter_phone = Column(String(50), nullable=True)

    # Issue Content
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)
    images = Column(Text, nullable=True)  # JSON list of file paths / URLs

    # Location
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    address = Column(String(500), nullable=True)

    # Classification (from Classifier Agent)
    category = Column(String(50), nullable=True, index=True)
    sub_category = Column(String(100), nullable=True)

    # AI Analysis
    ai_confidence = Column(Float, nullable=True)
    ai_reasoning = Column(Text, nullable=True)

    # Priority (from Prioritizer Agent)
    priority = Column(Integer, nullable=True, index=True)
    priority_reasoning = Column(Text, nullable=True)
    priority_factors = Column(Text, nullable=True)  # JSON dict of factor scores

    # Routing (from Router Agent)
    department_id = Column(String(36), ForeignKey("departments.id"), nullable=True)
    sla_deadline = Column(DateTime, nullable=True)
    routing_reasoning = Column(Text, nullable=True)

    # Duplicate Detection (from Deduplicator Agent)
    is_duplicate = Column(Boolean, default=False)
    duplicate_of_id = Column(String(36), ForeignKey("issues.id"), nullable=True)
    cluster_id = Column(String(36), nullable=True)
    report_count = Column(Integer, default=1)
    similarity_score = Column(Float, nullable=True)

    # Status
    status = Column(String(20), default="open", nullable=False, index=True)

    # Processing
    processing_status = Column(String(20), default="pending")  # pending | processing | completed | error
    processing_error = Column(Text, nullable=True)
    processing_time = Column(Float, nullable=True)  # total seconds

    # Timestamps
    created_at = Column(DateTime, default=_utcnow, nullable=False)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)
    resolved_at = Column(DateTime, nullable=True)

    # Relationships
    department = relationship("Department", back_populates="issues")
    updates = relationship("IssueUpdate", back_populates="issue", order_by="IssueUpdate.created_at")
    duplicate_parent = relationship("Issue", remote_side=[id], foreign_keys=[duplicate_of_id])

    # Indexes
    __table_args__ = (
        Index("ix_issues_status_priority", "status", "priority"),
        Index("ix_issues_category_status", "category", "status"),
    )

    def __repr__(self):
        return f"<Issue {self.ticket_number}>"


# ─────────────────────────────────────────────
# Issue Updates (Activity Log)
# ─────────────────────────────────────────────
class IssueUpdate(Base):
    __tablename__ = "issue_updates"

    id = Column(String(36), primary_key=True, default=_uuid)
    issue_id = Column(String(36), ForeignKey("issues.id"), nullable=False, index=True)

    action = Column(String(100), nullable=False)   # e.g. "status_change", "classified", "routed"
    details = Column(Text, nullable=True)
    previous_value = Column(String(255), nullable=True)
    new_value = Column(String(255), nullable=True)
    performed_by = Column(String(255), default="system")

    created_at = Column(DateTime, default=_utcnow, nullable=False)

    # Relationships
    issue = relationship("Issue", back_populates="updates")

    def __repr__(self):
        return f"<IssueUpdate {self.action} on {self.issue_id}>"


# ─────────────────────────────────────────────
# Chat Messages
# ─────────────────────────────────────────────
class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(String(36), primary_key=True, default=_uuid)
    session_id = Column(String(36), nullable=False, index=True)

    role = Column(String(20), nullable=False)      # "user" | "assistant"
    content = Column(Text, nullable=False)
    context = Column(Text, nullable=True)           # JSON: images, location, etc.

    created_at = Column(DateTime, default=_utcnow, nullable=False)

    def __repr__(self):
        return f"<ChatMessage {self.role} in {self.session_id}>"
