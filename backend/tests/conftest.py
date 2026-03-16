"""
Shared test fixtures for the CityPulse test suite.
"""

import os
import json
import pytest
from unittest.mock import MagicMock, patch
from io import BytesIO

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Force test database before importing app modules
os.environ["DATABASE_URL"] = "sqlite:///test_citypulse.db"

from app.database import Base, get_db
from app.models.database_models import Department, Issue, IssueUpdate
from app.main import app

from fastapi.testclient import TestClient


# ─── Database Fixtures ───

@pytest.fixture(scope="session")
def engine():
    """Create a test database engine."""
    engine = create_engine("sqlite:///test_citypulse.db", echo=False)
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    # Cleanup file
    try:
        os.remove("test_citypulse.db")
    except OSError:
        pass


@pytest.fixture
def db_session(engine):
    """Create a fresh database session for each test."""
    Session = sessionmaker(bind=engine)
    session = Session()
    # Clear tables
    session.query(IssueUpdate).delete()
    session.query(Issue).delete()
    session.query(Department).delete()
    session.commit()
    yield session
    session.rollback()
    session.close()


@pytest.fixture
def seeded_db(db_session):
    """Seed the test database with departments and sample issues."""
    departments_data = [
        {"name": "Roads & Transportation", "description": "Road repairs, potholes, sidewalks", "contact_email": "roads@city.gov", "categories": json.dumps(["roads"])},
        {"name": "Water & Sewage", "description": "Water supply, leaks, drains", "contact_email": "water@city.gov", "categories": json.dumps(["water"])},
        {"name": "Street Lighting", "description": "Street lights, electrical", "contact_email": "lighting@city.gov", "categories": json.dumps(["lighting"])},
        {"name": "Sanitation & Waste", "description": "Garbage, recycling", "contact_email": "sanitation@city.gov", "categories": json.dumps(["sanitation"])},
        {"name": "Parks & Recreation", "description": "Parks, playgrounds", "contact_email": "parks@city.gov", "categories": json.dumps(["parks"])},
        {"name": "Traffic Management", "description": "Traffic signals, signs", "contact_email": "traffic@city.gov", "categories": json.dumps(["traffic"])},
        {"name": "Building & Structures", "description": "Building safety", "contact_email": "buildings@city.gov", "categories": json.dumps(["buildings"])},
        {"name": "General Services", "description": "Other issues", "contact_email": "general@city.gov", "categories": json.dumps(["other"])},
    ]
    departments = []
    for d in departments_data:
        dept = Department(**d)
        db_session.add(dept)
        departments.append(dept)
    db_session.flush()

    # Sample issues
    issues_data = [
        {"ticket_number": "CP-TEST-0001", "title": "Large pothole on Main St", "description": "Large pothole on Main Street near intersection with Oak Ave. About 2 feet wide.", "latitude": 40.7128, "longitude": -74.0060, "category": "roads", "sub_category": "pothole", "priority": 8, "status": "open", "department_id": departments[0].id},
        {"ticket_number": "CP-TEST-0002", "title": "Broken street light", "description": "Street light on Elm Drive not working for 3 days.", "latitude": 40.7135, "longitude": -74.0070, "category": "lighting", "sub_category": "outage", "priority": 6, "status": "in-progress", "department_id": departments[2].id},
        {"ticket_number": "CP-TEST-0003", "title": "Water leak on Park Blvd", "description": "Water leaking from the fire hydrant on Park Boulevard.", "latitude": 40.7150, "longitude": -74.0080, "category": "water", "sub_category": "leak", "priority": 9, "status": "open", "department_id": departments[1].id},
    ]
    issues = []
    for d in issues_data:
        issue = Issue(**d, images="[]")
        db_session.add(issue)
        issues.append(issue)
    db_session.flush()

    # Activity logs
    for issue in issues:
        db_session.add(IssueUpdate(issue_id=issue.id, action="created", details="Test issue created.", performed_by="test"))
    db_session.commit()

    return {"departments": departments, "issues": issues}


# ─── FastAPI Client Fixture ───

@pytest.fixture
def client(seeded_db, db_session):
    """FastAPI test client with seeded database."""
    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ─── Mock Bedrock Client Fixture ───

@pytest.fixture
def mock_bedrock_client():
    """Create a mocked Bedrock client."""
    client = MagicMock()
    return client


def make_bedrock_response(output_json: dict) -> dict:
    """Helper: create a mock Bedrock invoke_model response."""
    body = json.dumps({
        "output": {
            "message": {
                "content": [{"text": json.dumps(output_json)}]
            }
        }
    }).encode()
    mock_body = MagicMock()
    mock_body.read.return_value = body
    return {"body": mock_body}


def make_embed_response(embedding: list) -> dict:
    """Helper: create a mock Bedrock embedding response."""
    body = json.dumps({"embedding": embedding}).encode()
    mock_body = MagicMock()
    mock_body.read.return_value = body
    return {"body": mock_body}
