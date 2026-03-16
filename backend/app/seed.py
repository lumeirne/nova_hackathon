"""
Database seeding script.
Creates default departments and sample issues for development.
"""

import json
import random
from datetime import datetime, timezone, timedelta

from app.database import SessionLocal, init_db
from app.models.database_models import Department, Issue, IssueUpdate


DEPARTMENTS = [
    {
        "name": "Roads & Transportation",
        "description": "Handles road damage, potholes, signage, and pavement issues",
        "contact_email": "roads@citypulse.gov",
        "categories": json.dumps(["roads"]),
    },
    {
        "name": "Water & Sewage",
        "description": "Handles water supply, leaks, drainage, and sewage issues",
        "contact_email": "water@citypulse.gov",
        "categories": json.dumps(["water"]),
    },
    {
        "name": "Street Lighting",
        "description": "Handles street light outages, damaged fixtures, and electrical issues",
        "contact_email": "lighting@citypulse.gov",
        "categories": json.dumps(["lighting"]),
    },
    {
        "name": "Sanitation & Waste",
        "description": "Handles garbage collection, illegal dumping, and waste management",
        "contact_email": "sanitation@citypulse.gov",
        "categories": json.dumps(["sanitation"]),
    },
    {
        "name": "Parks & Recreation",
        "description": "Handles park maintenance, playground safety, and green spaces",
        "contact_email": "parks@citypulse.gov",
        "categories": json.dumps(["parks"]),
    },
    {
        "name": "Traffic Management",
        "description": "Handles traffic signals, congestion, and traffic safety",
        "contact_email": "traffic@citypulse.gov",
        "categories": json.dumps(["traffic"]),
    },
    {
        "name": "Building & Structures",
        "description": "Handles unsafe buildings, construction complaints, and structural issues",
        "contact_email": "buildings@citypulse.gov",
        "categories": json.dumps(["buildings"]),
    },
    {
        "name": "General Services",
        "description": "Handles miscellaneous urban issues not covered by other departments",
        "contact_email": "general@citypulse.gov",
        "categories": json.dumps(["other"]),
    },
]


SAMPLE_ISSUES = [
    {
        "ticket_number": "CP-2026-0001",
        "title": "Large pothole on Main Street",
        "description": "There is a large pothole approximately 2 feet wide on Main Street near the intersection with Oak Avenue. It is causing traffic to swerve dangerously.",
        "category": "roads",
        "sub_category": "pothole",
        "priority": 8,
        "status": "open",
        "latitude": 40.7128,
        "longitude": -74.0060,
        "address": "123 Main Street",
        "ai_confidence": 0.95,
        "ai_reasoning": "Clear description of road damage with safety implications.",
        "priority_reasoning": "High priority due to traffic safety risk and major road location.",
    },
    {
        "ticket_number": "CP-2026-0002",
        "title": "Broken street light on Elm Drive",
        "description": "Street light has been out for 3 days on Elm Drive between houses #45 and #47. Very dark at night, safety concern for pedestrians.",
        "category": "lighting",
        "sub_category": "outage",
        "priority": 6,
        "status": "in-progress",
        "latitude": 40.7145,
        "longitude": -74.0035,
        "address": "45 Elm Drive",
        "ai_confidence": 0.92,
        "ai_reasoning": "Street light outage confirmed from description.",
        "priority_reasoning": "Medium-high priority due to pedestrian safety at night.",
    },
    {
        "ticket_number": "CP-2026-0003",
        "title": "Water leak at Park Boulevard",
        "description": "Continuous water leak from a fire hydrant at Park Boulevard. Water pooling on the road and creating slippery conditions.",
        "category": "water",
        "sub_category": "leak",
        "priority": 9,
        "status": "open",
        "latitude": 40.7110,
        "longitude": -74.0080,
        "address": "200 Park Boulevard",
        "ai_confidence": 0.97,
        "ai_reasoning": "Water infrastructure leak with road safety hazard.",
        "priority_reasoning": "Critical: water waste and road safety hazard.",
    },
    {
        "ticket_number": "CP-2026-0004",
        "title": "Overflowing garbage bins in Central Park",
        "description": "Multiple garbage bins near the Central Park playground are overflowing. Trash is scattered around the area. Unsanitary conditions.",
        "category": "sanitation",
        "sub_category": "overflow",
        "priority": 5,
        "status": "open",
        "latitude": 40.7150,
        "longitude": -74.0050,
        "address": "Central Park Playground Area",
        "ai_confidence": 0.90,
        "ai_reasoning": "Sanitation issue at public park area.",
        "priority_reasoning": "Moderate priority, public health concern in recreational area.",
    },
    {
        "ticket_number": "CP-2026-0005",
        "title": "Damaged playground equipment",
        "description": "The swing set at Riverside Park has a broken chain. Children could get hurt if they try to use it.",
        "category": "parks",
        "sub_category": "equipment_damage",
        "priority": 7,
        "status": "open",
        "latitude": 40.7165,
        "longitude": -74.0025,
        "address": "Riverside Park",
        "ai_confidence": 0.88,
        "ai_reasoning": "Playground safety issue involving broken equipment.",
        "priority_reasoning": "High priority due to child safety risk.",
    },
    {
        "ticket_number": "CP-2026-0006",
        "title": "Traffic light malfunction at 5th and Broadway",
        "description": "Traffic light at the intersection of 5th Avenue and Broadway is flashing red in all directions. Causing major traffic congestion during rush hour.",
        "category": "traffic",
        "sub_category": "signal_malfunction",
        "priority": 9,
        "status": "in-progress",
        "latitude": 40.7100,
        "longitude": -74.0100,
        "address": "5th Avenue & Broadway",
        "ai_confidence": 0.96,
        "ai_reasoning": "Traffic signal malfunction at major intersection.",
        "priority_reasoning": "Critical: major intersection safety and congestion impact.",
    },
    {
        "ticket_number": "CP-2026-0007",
        "title": "Crack in apartment building wall",
        "description": "Visible crack running along the exterior wall of the apartment at 78 Oak Street. Crack is about 3 feet long and appears to be getting wider.",
        "category": "buildings",
        "sub_category": "structural_damage",
        "priority": 8,
        "status": "open",
        "latitude": 40.7135,
        "longitude": -74.0070,
        "address": "78 Oak Street",
        "ai_confidence": 0.85,
        "ai_reasoning": "Structural concern on residential building.",
        "priority_reasoning": "High priority due to potential structural failure risk.",
    },
    {
        "ticket_number": "CP-2026-0008",
        "title": "Illegal dumping near river bank",
        "description": "Someone has dumped construction debris and old furniture near the river bank behind the community center. Environmental hazard.",
        "category": "sanitation",
        "sub_category": "illegal_dumping",
        "priority": 6,
        "status": "resolved",
        "latitude": 40.7120,
        "longitude": -74.0040,
        "address": "Behind Community Center, River Road",
        "ai_confidence": 0.91,
        "ai_reasoning": "Illegal dumping with environmental impact.",
        "priority_reasoning": "Medium-high priority due to environmental contamination risk.",
    },
    {
        "ticket_number": "CP-2026-0009",
        "title": "Sidewalk crumbling on Maple Avenue",
        "description": "The sidewalk on Maple Avenue between 2nd and 3rd Street is crumbling badly. Trip hazard for elderly residents.",
        "category": "roads",
        "sub_category": "sidewalk_damage",
        "priority": 5,
        "status": "open",
        "latitude": 40.7155,
        "longitude": -74.0065,
        "address": "Maple Avenue between 2nd and 3rd St",
        "ai_confidence": 0.89,
        "ai_reasoning": "Pedestrian infrastructure damage.",
        "priority_reasoning": "Moderate priority, accessibility concern for elderly.",
    },
    {
        "ticket_number": "CP-2026-0010",
        "title": "Graffiti on public library wall",
        "description": "Large graffiti tags have appeared on the east-facing wall of the public library on Cedar Lane.",
        "category": "other",
        "sub_category": "vandalism",
        "priority": 3,
        "status": "open",
        "latitude": 40.7140,
        "longitude": -74.0055,
        "address": "Cedar Lane Public Library",
        "ai_confidence": 0.93,
        "ai_reasoning": "Vandalism on public property.",
        "priority_reasoning": "Low priority, aesthetic concern with no safety risk.",
    },
]


def seed_database():
    """Seed the database with departments and sample issues."""
    init_db()
    db = SessionLocal()

    try:
        # Check if data already exists
        existing_depts = db.query(Department).count()
        if existing_depts > 0:
            print("Database already seeded. Skipping.")
            return

        # ── Create Departments ──
        dept_map = {}
        for dept_data in DEPARTMENTS:
            dept = Department(**dept_data)
            db.add(dept)
            db.flush()
            # Map category to department ID
            cats = json.loads(dept_data["categories"])
            for cat in cats:
                dept_map[cat] = dept.id
        print(f"Created {len(DEPARTMENTS)} departments.")

        # ── Create Sample Issues ──
        now = datetime.now(timezone.utc)
        for i, issue_data in enumerate(SAMPLE_ISSUES):
            issue_data = issue_data.copy()
            cat = issue_data.get("category", "other")
            issue_data["department_id"] = dept_map.get(cat)

            # Vary creation dates for realistic time spread
            issue_data["created_at"] = now - timedelta(days=random.randint(1, 30), hours=random.randint(0, 23))
            issue_data["updated_at"] = issue_data["created_at"] + timedelta(hours=random.randint(1, 48))

            # Set resolved_at for resolved issues
            if issue_data["status"] == "resolved":
                issue_data["resolved_at"] = issue_data["updated_at"]

            # SLA deadlines
            priority = issue_data.get("priority", 5)
            if priority >= 8:
                sla_hours = 24
            elif priority >= 5:
                sla_hours = 72
            else:
                sla_hours = 168  # 7 days
            issue_data["sla_deadline"] = issue_data["created_at"] + timedelta(hours=sla_hours)

            issue_data["processing_status"] = "completed"
            issue_data["report_count"] = 1
            issue_data["images"] = json.dumps([])

            issue = Issue(**issue_data)
            db.add(issue)
            db.flush()

            # Add creation activity log
            update = IssueUpdate(
                issue_id=issue.id,
                action="created",
                details="Issue report submitted and processed by AI pipeline.",
                performed_by="system",
                created_at=issue_data["created_at"],
            )
            db.add(update)

        db.commit()
        print(f"Created {len(SAMPLE_ISSUES)} sample issues with activity logs.")
        print("Database seeding complete!")

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
