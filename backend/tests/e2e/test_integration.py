"""
End-to-end integration tests (Tasks 8.1 — 8.7).

These tests verify complete user workflows across the system,
testing the integration between API endpoints, database, and mocked AI pipeline.
"""

import pytest
import json
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from datetime import datetime, timezone, timedelta


# ─────────────────────────────────────────────────────────────
# 8.1  Citizen Report Submission E2E
# ─────────────────────────────────────────────────────────────

class TestE2EReportSubmission:
    """8.1 — Full citizen report submission workflow."""

    def test_submit_report_creates_issue_in_db(self, client, db_session):
        """Submit a report → verify issue exists in DB."""
        from app.models.database_models import Issue

        r = client.post("/api/reports", data={
            "description": "Huge sinkhole on Broadway near Times Square. Very dangerous!",
            "latitude": "40.7580",
            "longitude": "-73.9855",
            "address": "Broadway & 42nd Street",
            "reporter_name": "Test Citizen",
            "reporter_email": "citizen@test.com",
        })
        assert r.status_code == 200
        ticket = r.json()["ticket_number"]

        # Verify in DB
        issue = db_session.query(Issue).filter(Issue.ticket_number == ticket).first()
        assert issue is not None
        assert issue.description == "Huge sinkhole on Broadway near Times Square. Very dangerous!"
        assert issue.latitude == 40.7580
        assert issue.longitude == -73.9855
        assert issue.reporter_name == "Test Citizen"
        assert issue.status == "open"
        assert issue.processing_status in ("pending", "processing", "error")  # background pipeline may run

    def test_submit_then_retrieve_via_api(self, client):
        """Submit → retrieve via issues API."""
        # Submit
        r = client.post("/api/reports", data={
            "description": "Broken bench in park near City Hall.",
            "latitude": "40.7127",
            "longitude": "-74.0059",
        })
        assert r.status_code == 200

        # Retrieve all issues - our submitted issue should appear
        r2 = client.get("/api/issues?pageSize=50")
        assert r2.status_code == 200
        tickets = [i["ticket_number"] for i in r2.json()["issues"]]
        assert r.json()["ticket_number"] in tickets


# ─────────────────────────────────────────────────────────────
# 8.2  Chat-Based Reporting E2E
# ─────────────────────────────────────────────────────────────

class TestE2EChatReporting:
    """8.2 — Full conversational reporting flow."""

    def test_chat_creates_issue_after_4_steps(self, client, db_session):
        """Complete chat flow should create an issue in the database."""
        from app.models.database_models import Issue

        sid = "e2e-chat-session-001"

        # Step 1: Description
        r1 = client.post("/api/chat", json={"session_id": sid, "message": "Large water main break on 7th Ave."})
        assert r1.json()["next_step"] == "images"

        # Step 2: Skip images
        r2 = client.post("/api/chat", json={"session_id": sid, "message": "skip"})
        assert r2.json()["next_step"] == "location"

        # Step 3: Location
        r3 = client.post("/api/chat", json={
            "session_id": sid,
            "message": "7th Avenue and 34th Street",
            "context": {"location": {"lat": 40.7505, "lng": -73.9934, "address": "7th Ave & 34th St"}},
        })
        assert r3.json()["next_step"] == "contact"

        # Step 4: Contact info → submit
        r4 = client.post("/api/chat", json={"session_id": sid, "message": "Jane E2E Tester"})
        assert r4.json()["next_step"] == "submit"
        assert "Ticket Number" in r4.json()["reply"] or "ticket" in r4.json()["reply"].lower()

        # Verify issue in DB
        issue = db_session.query(Issue).filter(
            Issue.description == "Large water main break on 7th Ave."
        ).first()
        assert issue is not None
        assert issue.status == "open"


# ─────────────────────────────────────────────────────────────
# 8.3  Issue Status Lifecycle E2E
# ─────────────────────────────────────────────────────────────

class TestE2EIssueLifecycle:
    """8.3 — Issue status transitions open → in-progress → resolved."""

    def test_full_lifecycle(self, client, seeded_db):
        """Transition an issue through all statuses."""
        issue_id = seeded_db["issues"][0].id

        # Verify starts as open
        r = client.get(f"/api/issues/{issue_id}")
        assert r.json()["status"] == "open"

        # → in-progress
        r2 = client.patch(f"/api/issues/{issue_id}/status", json={
            "status": "in-progress", "performed_by": "coordinator",
            "notes": "Dispatch crew assigned."
        })
        assert r2.status_code == 200
        assert r2.json()["status"] == "in-progress"

        # → resolved
        r3 = client.patch(f"/api/issues/{issue_id}/status", json={
            "status": "resolved", "performed_by": "coordinator",
            "notes": "Repair completed."
        })
        assert r3.status_code == 200
        assert r3.json()["status"] == "resolved"

        # Verify activity log has all transitions
        r4 = client.get(f"/api/issues/{issue_id}")
        actions = [e["action"] for e in r4.json()["activity_log"]]
        assert "created" in actions
        assert "status_change" in actions


# ─────────────────────────────────────────────────────────────
# 8.4  Dashboard Data Consistency E2E
# ─────────────────────────────────────────────────────────────

class TestE2EDashboardConsistency:
    """8.4 — Dashboard stats should match actual data."""

    def test_stats_match_issue_counts(self, client, seeded_db):
        """Dashboard stats should reflect actual issues."""
        # Get stats
        r = client.get("/api/dashboard/stats")
        stats = r.json()

        # Get all issues
        r2 = client.get("/api/issues?pageSize=100")
        issues = r2.json()["issues"]

        assert stats["total"] == len(issues)
        assert stats["open"] == sum(1 for i in issues if i["status"] == "open")
        assert stats["in_progress"] == sum(1 for i in issues if i["status"] == "in-progress")

    def test_category_distribution_matches(self, client, seeded_db):
        """Category distribution should match issue data."""
        r = client.get("/api/dashboard/by-category")
        categories = r.json()["data"]

        r2 = client.get("/api/issues?pageSize=100")
        issues = r2.json()["issues"]

        total_from_dist = sum(c["count"] for c in categories)
        assert total_from_dist == len(issues)

    def test_heatmap_has_geographic_data(self, client, seeded_db):
        """Heatmap should return issue locations."""
        r = client.get("/api/dashboard/heatmap")
        data = r.json()["data"]
        assert len(data) > 0
        for point in data:
            assert "lat" in point
            assert "lng" in point
            assert "intensity" in point


# ─────────────────────────────────────────────────────────────
# 8.5  Department Performance E2E
# ─────────────────────────────────────────────────────────────

class TestE2EDepartmentPerformance:
    """8.5 — Department performance metrics accuracy."""

    def test_department_metrics_after_resolution(self, client, seeded_db):
        """After resolving an issue, department should show updated metrics."""
        issue = seeded_db["issues"][0]  # Roads issue, priority 8

        # Resolve it
        client.patch(f"/api/issues/{issue.id}/status", json={
            "status": "resolved", "performed_by": "coordinator"
        })

        # Check department performance
        r = client.get("/api/dashboard/departments")
        depts = r.json()["departments"]
        roads_dept = next((d for d in depts if d["name"] == "Roads & Transportation"), None)

        assert roads_dept is not None
        assert roads_dept["resolved_count"] >= 1
        assert roads_dept["resolution_rate"] > 0


# ─────────────────────────────────────────────────────────────
# 8.6  Filtering & Pagination E2E
# ─────────────────────────────────────────────────────────────

class TestE2EFilteringPagination:
    """8.6 — Filter and pagination across the full stack."""

    def test_combined_filters(self, client, seeded_db):
        """Apply multiple filters simultaneously."""
        r = client.get("/api/issues?category=roads&status=open")
        assert r.status_code == 200
        data = r.json()
        for issue in data["issues"]:
            assert issue["category"] == "roads"
            assert issue["status"] == "open"

    def test_priority_range_filter(self, client, seeded_db):
        """Filter by priority range."""
        r = client.get("/api/issues?priority=8-10")
        assert r.status_code == 200
        data = r.json()
        for issue in data["issues"]:
            assert issue["priority"] >= 8

    def test_sorting_order(self, client, seeded_db):
        """Sort by priority ascending."""
        r = client.get("/api/issues?sortBy=priority&sortOrder=asc")
        assert r.status_code == 200
        priorities = [i["priority"] for i in r.json()["issues"] if i["priority"] is not None]
        assert priorities == sorted(priorities)

    def test_page_boundary(self, client, seeded_db):
        """Page beyond available data should return empty."""
        r = client.get("/api/issues?page=100&pageSize=10")
        assert r.status_code == 200
        assert len(r.json()["issues"]) == 0


# ─────────────────────────────────────────────────────────────
# 8.7  Cross-System Integration E2E
# ─────────────────────────────────────────────────────────────

class TestE2ECrossSystem:
    """8.7 — Cross-system data flow verification."""

    def test_submit_report_then_appears_in_dashboard(self, client, db_session):
        """New submission should increment dashboard totals."""
        # Get initial count
        r1 = client.get("/api/dashboard/stats")
        initial_total = r1.json()["total"]

        # Submit new report
        client.post("/api/reports", data={
            "description": "Fallen tree on Lexington Ave.",
            "latitude": "40.7620",
            "longitude": "-73.9680",
        })

        # Dashboard total should increase
        r2 = client.get("/api/dashboard/stats")
        assert r2.json()["total"] == initial_total + 1

    def test_issue_detail_matches_list_view(self, client, seeded_db):
        """Issue in list view should match detail view."""
        r_list = client.get("/api/issues")
        first_issue = r_list.json()["issues"][0]

        r_detail = client.get(f"/api/issues/{first_issue['id']}")
        detail = r_detail.json()

        assert detail["ticket_number"] == first_issue["ticket_number"]
        assert detail["title"] == first_issue["title"]
        assert detail["status"] == first_issue["status"]

    def test_departments_in_issues_match_departments_api(self, client, seeded_db):
        """Department names in issues should exist in departments API."""
        r_depts = client.get("/api/departments")
        dept_names = [d["name"] for d in r_depts.json()["departments"]]

        r_issues = client.get("/api/issues?pageSize=100")
        for issue in r_issues.json()["issues"]:
            if issue.get("department_name"):
                assert issue["department_name"] in dept_names, \
                    f"Department '{issue['department_name']}' not in departments API"
