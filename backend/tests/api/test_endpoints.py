"""
API endpoint tests (Task 4.8).
Tests all REST API endpoints using FastAPI TestClient with seeded DB.
"""

import pytest
import json
from datetime import datetime

from app.models.database_models import Issue


class TestHealthEndpoint:
    """Test /api/health."""

    def test_health_returns_ok(self, client):
        r = client.get("/api/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "healthy"
        assert data["service"] == "CityPulse API"


class TestIssuesEndpoint:
    """Test /api/issues endpoints."""

    def test_list_issues(self, client):
        """GET /api/issues should return paginated issues."""
        r = client.get("/api/issues")
        assert r.status_code == 200
        data = r.json()
        assert "issues" in data
        assert "pagination" in data
        assert data["pagination"]["totalCount"] == 3
        assert len(data["issues"]) == 3

    def test_list_issues_with_pagination(self, client):
        """Should support page and pageSize params."""
        r = client.get("/api/issues?page=1&pageSize=2")
        assert r.status_code == 200
        data = r.json()
        assert len(data["issues"]) == 2
        assert data["pagination"]["totalPages"] == 2

    def test_list_issues_filter_by_category(self, client):
        """Should filter issues by category."""
        r = client.get("/api/issues?category=roads")
        assert r.status_code == 200
        data = r.json()
        for issue in data["issues"]:
            assert issue["category"] == "roads"

    def test_list_issues_filter_by_status(self, client):
        """Should filter issues by status."""
        r = client.get("/api/issues?status=open")
        assert r.status_code == 200
        data = r.json()
        for issue in data["issues"]:
            assert issue["status"] == "open"

    def test_list_issues_sort_by_priority(self, client):
        """Should sort issues by priority descending."""
        r = client.get("/api/issues?sortBy=priority&sortOrder=desc")
        assert r.status_code == 200
        data = r.json()
        priorities = [i["priority"] for i in data["issues"] if i["priority"] is not None]
        assert priorities == sorted(priorities, reverse=True)

    def test_list_issues_include_location(self, client):
        """Should include location data when requested."""
        r = client.get("/api/issues?includeLocation=true")
        assert r.status_code == 200
        data = r.json()
        has_location = any(i.get("location") is not None for i in data["issues"])
        assert has_location

    def test_get_issue_detail(self, client, seeded_db):
        """GET /api/issues/{id} should return full details."""
        issue_id = seeded_db["issues"][0].id
        r = client.get(f"/api/issues/{issue_id}")
        assert r.status_code == 200
        data = r.json()
        assert data["id"] == issue_id
        assert data["ticket_number"] == "CP-TEST-0001"
        assert data["title"] == "Large pothole on Main St"
        assert "activity_log" in data
        assert len(data["activity_log"]) >= 1

    def test_get_issue_not_found(self, client):
        """Should return 404 for nonexistent issue."""
        r = client.get("/api/issues/nonexistent-id-xyz")
        assert r.status_code == 404

    def test_update_issue_status(self, client, seeded_db):
        """PATCH /api/issues/{id}/status should update status."""
        issue_id = seeded_db["issues"][0].id
        r = client.patch(
            f"/api/issues/{issue_id}/status",
            json={"status": "in-progress", "performed_by": "coordinator", "notes": "Starting work."}
        )
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "in-progress"
        assert data["activity_log_entry"]["action"] == "status_change"

    def test_update_issue_status_resolved(self, client, seeded_db):
        """Should set resolved_at when status is 'resolved'."""
        issue_id = seeded_db["issues"][1].id
        r = client.patch(
            f"/api/issues/{issue_id}/status",
            json={"status": "resolved", "performed_by": "coordinator"}
        )
        assert r.status_code == 200
        assert r.json()["status"] == "resolved"

    def test_update_issue_invalid_status(self, client, seeded_db):
        """Should reject invalid status values."""
        issue_id = seeded_db["issues"][0].id
        r = client.patch(
            f"/api/issues/{issue_id}/status",
            json={"status": "invalid-status", "performed_by": "coordinator"}
        )
        assert r.status_code == 400

    def test_update_nonexistent_issue(self, client):
        """Should return 404 for nonexistent issue."""
        r = client.patch(
            "/api/issues/fake-id-123/status",
            json={"status": "resolved", "performed_by": "coordinator"}
        )
        assert r.status_code == 404


class TestDashboardEndpoints:
    """Test /api/dashboard endpoints."""

    def test_dashboard_stats(self, client):
        """GET /api/dashboard/stats should return aggregate stats."""
        r = client.get("/api/dashboard/stats")
        assert r.status_code == 200
        data = r.json()
        assert data["total"] == 3
        assert data["open"] == 2
        assert data["in_progress"] == 1
        assert "avg_resolution_time_hours" in data

    def test_dashboard_by_category(self, client):
        """GET /api/dashboard/by-category should return distribution."""
        r = client.get("/api/dashboard/by-category")
        assert r.status_code == 200
        data = r.json()
        assert "data" in data
        assert len(data["data"]) > 0
        for item in data["data"]:
            assert "category" in item
            assert "count" in item

    def test_dashboard_by_priority(self, client):
        """GET /api/dashboard/by-priority should return distribution."""
        r = client.get("/api/dashboard/by-priority")
        assert r.status_code == 200
        data = r.json()
        assert "data" in data

    def test_dashboard_trend(self, client):
        """GET /api/dashboard/trend should return time-series data."""
        r = client.get("/api/dashboard/trend?period=month")
        assert r.status_code == 200
        data = r.json()
        assert "data" in data

    def test_dashboard_heatmap(self, client):
        """GET /api/dashboard/heatmap should return geographic data."""
        r = client.get("/api/dashboard/heatmap")
        assert r.status_code == 200
        data = r.json()
        assert "data" in data
        # Our seeded data has lat/lng
        assert len(data["data"]) > 0

    def test_dashboard_departments(self, client):
        """GET /api/dashboard/departments should return performance metrics."""
        r = client.get("/api/dashboard/departments")
        assert r.status_code == 200
        data = r.json()
        assert "departments" in data
        assert len(data["departments"]) == 8


class TestDepartmentsEndpoint:
    """Test /api/departments endpoints."""

    def test_list_departments(self, client):
        """GET /api/departments should return all departments."""
        r = client.get("/api/departments")
        assert r.status_code == 200
        data = r.json()
        assert "departments" in data
        assert len(data["departments"]) == 8

    def test_get_department_detail(self, client, seeded_db):
        """GET /api/departments/{id} should return department info."""
        dept_id = seeded_db["departments"][0].id
        r = client.get(f"/api/departments/{dept_id}")
        assert r.status_code == 200
        data = r.json()
        assert data["name"] == "Roads & Transportation"
        assert "contact_email" in data

    def test_get_department_not_found(self, client):
        """Should return 404 for nonexistent department."""
        r = client.get("/api/departments/fake-dept-id")
        assert r.status_code == 404


class TestReportSubmission:
    """Test /api/reports endpoint."""

    def test_submit_report(self, client):
        """POST /api/reports should create a new issue."""
        r = client.post(
            "/api/reports",
            data={
                "description": "There is a large pothole on Baker Street causing traffic.",
                "latitude": "40.7128",
                "longitude": "-74.0060",
                "address": "Baker Street",
            },
        )
        assert r.status_code == 200
        data = r.json()
        assert "ticket_number" in data
        assert data["ticket_number"].startswith("CP-")
        assert data["status"] == "processing"

    def test_submit_report_with_contact_info(self, client):
        """Should accept optional contact info."""
        r = client.post(
            "/api/reports",
            data={
                "description": "Broken bench in Central Park.",
                "latitude": "40.7829",
                "longitude": "-73.9654",
                "reporter_name": "Jane Doe",
                "reporter_email": "jane@example.com",
            },
        )
        assert r.status_code == 200
        assert r.json()["ticket_number"].startswith("CP-")


class TestChatEndpoint:
    """Test /api/chat endpoint."""

    def test_chat_first_message(self, client):
        """First message should advance to images step."""
        r = client.post(
            "/api/chat",
            json={
                "session_id": "test-session-001",
                "message": "There's a huge pothole on 5th Avenue.",
            },
        )
        assert r.status_code == 200
        data = r.json()
        assert data["next_step"] == "images"
        assert "reply" in data

    def test_chat_second_message_skip_images(self, client):
        """Second message (skip images) should advance to location step."""
        session_id = "test-session-002"
        # Step 1: description
        client.post("/api/chat", json={"session_id": session_id, "message": "Broken fire hydrant."})
        # Step 2: skip images
        r = client.post("/api/chat", json={"session_id": session_id, "message": "skip"})
        assert r.status_code == 200
        assert r.json()["next_step"] == "location"

    def test_chat_full_flow(self, client):
        """Full 4-step chat flow should end with submission."""
        sid = "test-session-full"
        # Step 1: description
        client.post("/api/chat", json={"session_id": sid, "message": "Fallen tree blocking sidewalk."})
        # Step 2: images
        client.post("/api/chat", json={"session_id": sid, "message": "skip"})
        # Step 3: location
        client.post("/api/chat", json={
            "session_id": sid,
            "message": "Central Park West",
            "context": {"location": {"lat": 40.7829, "lng": -73.9654, "address": "Central Park West"}},
        })
        # Step 4: contact
        r = client.post("/api/chat", json={"session_id": sid, "message": "John Smith"})

        assert r.status_code == 200
        data = r.json()
        assert data["next_step"] == "submit"
        assert "Ticket Number" in data["reply"] or "ticket" in data["reply"].lower()

    def test_chat_full_flow_after_restart_ticket_collision_guard(self, client, db_session):
        """Chat submit should not fail even if CP-<year>-0001 already exists."""
        year = datetime.now().year
        existing = Issue(
            ticket_number=f"CP-{year}-0001",
            title="Existing ticket",
            description="Pre-existing record to simulate process restart.",
            latitude=40.7128,
            longitude=-74.0060,
            images="[]",
            status="open",
            processing_status="pending",
        )
        db_session.add(existing)
        db_session.commit()

        sid = "test-session-restart-safe"
        client.post("/api/chat", json={"session_id": sid, "message": "Pothole by Main Street."})
        client.post("/api/chat", json={"session_id": sid, "message": "skip"})
        client.post("/api/chat", json={
            "session_id": sid,
            "message": "Main Street",
            "context": {"location": {"lat": 40.7128, "lng": -74.0060, "address": "Main Street NY"}},
        })

        r = client.post("/api/chat", json={"session_id": sid, "message": "skip"})
        assert r.status_code == 200
        assert r.json()["next_step"] == "submit"
