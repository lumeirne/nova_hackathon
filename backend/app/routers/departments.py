"""
Department endpoints — list and detail views.
"""

import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.database_models import Department
from app.models.schemas import DepartmentSchema

router = APIRouter(prefix="/api", tags=["departments"])


@router.get("/departments")
def list_departments(db: Session = Depends(get_db)):
    """List all departments."""
    departments = db.query(Department).all()
    result = []
    for dept in departments:
        cats = json.loads(dept.categories) if dept.categories else []
        result.append(DepartmentSchema(
            id=dept.id,
            name=dept.name,
            description=dept.description,
            contact_email=dept.contact_email,
            categories=cats,
        ))
    return {"departments": result}


@router.get("/departments/{dept_id}")
def get_department(dept_id: str, db: Session = Depends(get_db)):
    """Get department details."""
    dept = db.query(Department).filter(Department.id == dept_id).first()
    if not dept:
        raise HTTPException(404, detail={"error": "Department not found", "departmentId": dept_id})

    cats = json.loads(dept.categories) if dept.categories else []
    return DepartmentSchema(
        id=dept.id,
        name=dept.name,
        description=dept.description,
        contact_email=dept.contact_email,
        categories=cats,
    )
