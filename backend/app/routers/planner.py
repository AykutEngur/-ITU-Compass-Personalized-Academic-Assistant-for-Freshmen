from fastapi import APIRouter, Depends, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_student
from app.models import User
from app.services.curriculum import load_version, student_grades
from app.services.planner import course_guidance, eligibility_for
from app.services.graduation import graduation_progress
from app.services.whatif import run_scenario, ScenarioError

router = APIRouter(prefix="/api", tags=["planner"])

NO_VERSION = "No applicable curriculum version could be selected for your department and entry year, so this feature is not available yet."


def student_curriculum(db, user):
    profile = user.profile
    if profile is None or profile.curriculum_version_id is None:
        raise HTTPException(status_code=409, detail=NO_VERSION)
    courses, rules, requirements = load_version(db, profile.curriculum_version_id)
    return profile, courses, rules, requirements


class Change(BaseModel):
    course_code: str
    outcome: str
    grade: str | None = None


class Scenario(BaseModel):
    changes: list[Change]


@router.get("/planner/courses")
def curriculum_courses(user: User = Depends(require_student), db: Session = Depends(get_db)):
    profile, courses, rules, requirements = student_curriculum(db, user)
    grades = student_grades(db, profile)
    return [
        {"grade": grades.get(c.course_code), "course_code": c.course_code, "name": c.name, "credits": c.credits, "category": c.category, "semester": c.semester}
        for c in sorted(courses, key=lambda c: ((c.semester or 99), c.course_code))
    ]


@router.get("/planner/eligibility/{course_code}")
def eligibility(course_code: str, user: User = Depends(require_student), db: Session = Depends(get_db)):
    profile, courses, rules, requirements = student_curriculum(db, user)
    result = eligibility_for(courses, rules, student_grades(db, profile), course_code.upper())
    if result is None:
        raise HTTPException(status_code=404, detail="This course is not in your curriculum")
    return result


@router.get("/planner/guidance")
def guidance(user: User = Depends(require_student), db: Session = Depends(get_db)):
    profile, courses, rules, requirements = student_curriculum(db, user)
    return course_guidance(courses, rules, student_grades(db, profile))


@router.post("/planner/what-if")
def what_if(data: Scenario, user: User = Depends(require_student), db: Session = Depends(get_db)):
    profile, courses, rules, requirements = student_curriculum(db, user)
    changes = [c.model_dump() for c in data.changes]
    if not changes:
        raise HTTPException(status_code=422, detail="Choose at least one course for the scenario")
    try:
        return run_scenario(courses, rules, requirements, student_grades(db, profile), changes)
    except ScenarioError as e:
        raise HTTPException(status_code=422, detail=str(e))


NO_REQUIREMENTS = "Graduation requirements are not defined for your curriculum version yet, so progress cannot be calculated."


@router.get("/graduation")
def graduation(user: User = Depends(require_student), db: Session = Depends(get_db)):
    profile, courses, rules, requirements = student_curriculum(db, user)
    if not requirements:
        raise HTTPException(status_code=409, detail=NO_REQUIREMENTS)
    grades = student_grades(db, profile)
    result = graduation_progress(courses, requirements, grades)
    if profile.department.code == "SBL" and {"ISE 102", "ISE 315"} <= {c.course_code for c in courses}:
        from app.services.grades import grade_at_least, GRADE_POINTS
        graded = [(c.credits, GRADE_POINTS[grades[c.course_code]]) for c in courses
                  if grades.get(c.course_code) in GRADE_POINTS and c.credits]
        credits = sum(cr for cr, _ in graded)
        points = sum(cr * gp for cr, gp in graded)
        result["suny"] = {
            "estimate": round(points / credits, 3) if credits else None,
            "entry_year": profile.entry_year,
            "checks": [
                {"term": term, "minimum": minimum,
                 "pending": [code for code in codes if not grade_at_least(grades.get(code), minimum)],
                 "threshold": threshold,
                 "gpa_ok": points >= threshold * credits if credits and threshold else None}
                for term, minimum, codes, threshold in [
                    (3, "DD", ["ISE 102", "ISE 112", "MTH 102"], 1.9),
                    (7, "DC", ["ISE 302", "ISE 315"], None),
                    (8, None, [], 2.0),
                ]
            ],
        }
        if result["all_requirements_met"]:
            result["notice"] = "ITU course requirements complete. Verify GPA, internship and both universities’ degree audits separately."
    return result


@router.post("/graduation/worksheet")
def worksheet(file: UploadFile, user: User = Depends(require_student), db: Session = Depends(get_db)):
    from app.services.degreeworks import parse_pdf
    profile, *_ = student_curriculum(db, user)
    if profile.department.code != "SBL":
        raise HTTPException(403, "Select the SBL program to review this audit.")
    raw = file.file.read(5_000_001)
    if len(raw) > 5_000_000:
        raise HTTPException(413, "Choose a PDF under 5 MB.")
    try:
        return parse_pdf(raw)
    except ValueError:
        raise HTTPException(422, "Cannot verify this layout. Use the original 2024–25 IS worksheet PDF with all four remaining credit totals.")
