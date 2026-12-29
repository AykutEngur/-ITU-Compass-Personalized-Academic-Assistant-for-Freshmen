import json

from app.services.provenance import official_url
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_student
from app.models import User
from app.models_extra import FacultyProfile
from app.services.matching import match_faculty
from app.services.assistant_ai import expand_topic

router = APIRouter(prefix="/api/supervisors", tags=["supervisors"])

NOTICE = "This match is advisory only. It does not mean the faculty member accepts students or is available."
NO_MATCH = "No relevant faculty profile was found. Try different or more general keywords."


def verified(db):
    return [p for p in db.scalars(select(FacultyProfile)).all() if official_url(p.official_url)]


@router.get("/departments")
def departments(user: User = Depends(require_student), db: Session = Depends(get_db)):
    counts = {}
    for p in verified(db):
        counts.setdefault((p.department.code, p.department.name), []).append(p)
    return [{"code": code, "name": name, "count": len(rows)} for (code, name), rows in sorted(counts.items())]


@router.get("/directory/{code}")
def directory(code: str, user: User = Depends(require_student), db: Session = Depends(get_db)):
    """Everyone listed for one department, so a student can browse without knowing the right keyword."""
    results = [{
        "faculty_id": p.faculty_id, "name": p.name, "title": p.title, "department_code": p.department.code,
        "score": 0, "shared_terms": [], "matched_areas": [], "areas": json.loads(p.research_areas)[:6],
        "related_work": [], "official_url": p.official_url, "last_verified_at": p.last_verified_at.isoformat(),
    } for p in sorted(verified(db), key=lambda p: p.name) if p.department.code == code.upper()]
    return {"results": results, "notice": NOTICE, "message": None if results else NO_MATCH}


class MatchRequest(BaseModel):
    query: str


@router.post("/match")
def match(data: MatchRequest, user: User = Depends(require_student), db: Session = Depends(get_db)):
    if len(data.query.strip()) < 3:
        raise HTTPException(status_code=422, detail="Enter your research interests, a thesis topic or keywords")
    profiles = verified(db)
    keywords = expand_topic(data.query)
    results = match_faculty(profiles, f"{data.query} {keywords}" if keywords else data.query)
    return {"results": results, "notice": NOTICE, "message": None if results else NO_MATCH,
            "ai_keywords": keywords}
