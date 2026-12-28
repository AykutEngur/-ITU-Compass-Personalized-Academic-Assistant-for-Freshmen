from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_student
from app.models import User, Department, CurriculumVersion, StudentProfile
from app.schemas import ProfileUpdate, ProfileOut, DepartmentOut, CurriculumOut

router = APIRouter(prefix="/api/profile", tags=["profile"])

NO_CURRICULUM = (
    "There is no supported curriculum for this department and entry year yet. "
    "The planner, what-if and graduation tracker are not available, but the assistant still works."
)


def find_curriculum(db, department_id, entry_year):
    return db.scalar(
        select(CurriculumVersion).where(
            CurriculumVersion.department_id == department_id,
            CurriculumVersion.is_validated == True,
            CurriculumVersion.entry_year_from <= entry_year,
            or_(CurriculumVersion.entry_year_to == None, CurriculumVersion.entry_year_to >= entry_year),
        )
    )


def get_or_create_profile(db, user):
    if user.profile is None:
        user.profile = StudentProfile()
        db.commit()
        db.refresh(user)
    return user.profile


def profile_out(user, profile):
    department = None
    if profile.department:
        department = DepartmentOut(
            department_id=profile.department.department_id,
            code=profile.department.code,
            name=profile.department.name,
        )
    curriculum = None
    if profile.curriculum_version:
        cv = profile.curriculum_version
        curriculum = CurriculumOut(
            curriculum_version_id=cv.curriculum_version_id,
            department_code=cv.department.code,
            entry_year_from=cv.entry_year_from,
            entry_year_to=cv.entry_year_to,
        )
    is_complete = profile.department_id is not None and profile.entry_year is not None
    notice = None
    if not is_complete:
        notice = "Please complete your profile by choosing your department and entry year."
    elif curriculum is None:
        notice = NO_CURRICULUM
    return ProfileOut(
        display_name=user.display_name,
        email=user.email,
        department=department,
        entry_year=profile.entry_year,
        class_level=profile.class_level,
        research_interests=profile.research_interests,
        curriculum=curriculum,
        is_complete=is_complete,
        notice=notice,
    )


@router.get("", response_model=ProfileOut)
def get_profile(user: User = Depends(require_student), db: Session = Depends(get_db)):
    profile = get_or_create_profile(db, user)
    return profile_out(user, profile)


@router.put("", response_model=ProfileOut)
def update_profile(data: ProfileUpdate, user: User = Depends(require_student), db: Session = Depends(get_db)):
    department = db.get(Department, data.department_id)
    if department is None:
        raise HTTPException(status_code=422, detail="Please choose a department from the list")

    profile = get_or_create_profile(db, user)
    profile.department_id = department.department_id
    profile.entry_year = data.entry_year
    profile.class_level = data.class_level
    interests = (data.research_interests or "").strip()
    profile.research_interests = interests or None

    curriculum = find_curriculum(db, department.department_id, data.entry_year)
    profile.curriculum_version_id = curriculum.curriculum_version_id if curriculum else None

    db.commit()
    db.refresh(profile)
    return profile_out(user, profile)
