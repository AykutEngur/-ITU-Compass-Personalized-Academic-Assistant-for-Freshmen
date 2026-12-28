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

router = APIRouter(prefix="/api/supervisors", tags=["supervisors"])

NOTICE = "This match is advisory only. It does not mean the faculty member accepts students or is available."
NO_MATCH = "No relevant faculty profile was found. Try different or more general keywords."


class MatchRequest(BaseModel):
    query: str


@router.post("/match")
def match(data: MatchRequest, user: User = Depends(require_student), db: Session = Depends(get_db)):
    if len(data.query.strip()) < 3:
        raise HTTPException(status_code=422, detail="Enter your research interests, a thesis topic or keywords")
    profiles = db.scalars(select(FacultyProfile)).all()
    results = match_faculty([p for p in profiles if official_url(p.official_url)], data.query)
    return {"results": results, "notice": NOTICE, "message": None if results else NO_MATCH}
