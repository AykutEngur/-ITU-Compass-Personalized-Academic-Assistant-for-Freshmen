from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_student
from app.models import User
from app.models_academic import Course, CompletedCourse
from app.services.grades import is_valid_grade, is_passing, parse_semester, semester_key

router = APIRouter(prefix="/api/profile/courses", tags=["completed courses"])


class CourseRecordIn(BaseModel):
    course_code: str
    semester: str
    letter_grade: str
    confirm_retake: bool = False


def field_error(field, message):
    return HTTPException(status_code=422, detail={"message": message, "field": field})


def require_curriculum(user):
    profile = user.profile
    if profile is None or profile.curriculum_version_id is None:
        raise HTTPException(status_code=409, detail="Save your department and entry year first. Courses come from your applicable curriculum.")
    return profile


def validate_record(db, profile, data):
    code = data.course_code.strip().upper()
    course = db.scalar(select(Course).where(
        Course.curriculum_version_id == profile.curriculum_version_id,
        Course.course_code == code,
    ))
    if course is None:
        raise field_error("course_code", "This course is not in your curriculum")
    grade = data.letter_grade.strip().upper()
    if course.category == "NONCREDIT":
        if grade not in {"BL", "BZ"}:
            raise field_error("letter_grade", "Choose BL or BZ for a non-credit course")
    elif not is_valid_grade(grade):
        raise field_error("letter_grade", "Grade must be on the ITU letter-grade scale (AA ... FF, VF)")
    parsed = parse_semester(data.semester.strip())
    if parsed is None:
        raise field_error("semester", "Semester must look like '2025 Fall'")
    year = parsed[0]
    if profile.entry_year and year < profile.entry_year:
        raise field_error("semester", "Semester is before your entry year")
    if year > date.today().year:
        raise field_error("semester", "Semester cannot be in the future")
    return course, data.semester.strip(), grade


def records_out(db, profile):
    rows = db.scalars(select(CompletedCourse).join(Course).where(CompletedCourse.profile_id == profile.profile_id, Course.curriculum_version_id == profile.curriculum_version_id)).all()
    latest = {}
    for r in rows:
        code = r.course.course_code
        if code not in latest or semester_key(r.semester) >= semester_key(latest[code].semester):
            latest[code] = r
    attempts = {}
    for r in rows:
        attempts[r.course.course_code] = attempts.get(r.course.course_code, 0) + 1
    result = []
    for r in sorted(rows, key=lambda r: (semester_key(r.semester), r.course.course_code)):
        code = r.course.course_code
        if is_passing(r.letter_grade):
            status = "Passed"
        else:
            status = "Not passed"
        if attempts[code] > 1 and latest[code].record_id == r.record_id:
            status += " · latest attempt"
        result.append({
            "record_id": r.record_id,
            "course_code": code,
            "name": r.course.name,
            "credits": r.course.credits,
            "semester": r.semester,
            "letter_grade": r.letter_grade,
            "status": status,
            "is_latest": latest[code].record_id == r.record_id,
        })
    return result


@router.get("")
def list_records(user: User = Depends(require_student), db: Session = Depends(get_db)):
    profile = user.profile
    if profile is None:
        return []
    return records_out(db, profile)


@router.post("", status_code=201)
def add_record(data: CourseRecordIn, user: User = Depends(require_student), db: Session = Depends(get_db)):
    profile = require_curriculum(user)
    course, semester, grade = validate_record(db, profile, data)
    existing = db.scalars(select(CompletedCourse).where(
        CompletedCourse.profile_id == profile.profile_id,
        CompletedCourse.course_id == course.course_id,
    )).all()
    if any(r.semester == semester for r in existing):
        raise field_error("semester", "You already have a record for this course in this semester")
    if existing and not data.confirm_retake:
        raise HTTPException(status_code=409, detail={
            "message": f"You already have a record for {course.course_code}. Is this a retake?",
            "needs_retake_confirmation": True,
        })
    db.add(CompletedCourse(profile_id=profile.profile_id, course_id=course.course_id, semester=semester, letter_grade=grade))
    db.commit()
    return records_out(db, profile)


@router.put("/{record_id}")
def edit_record(record_id: int, data: CourseRecordIn, user: User = Depends(require_student), db: Session = Depends(get_db)):
    profile = require_curriculum(user)
    record = db.get(CompletedCourse, record_id)
    if record is None or record.profile_id != profile.profile_id:
        raise HTTPException(status_code=404, detail="Record not found")
    course, semester, grade = validate_record(db, profile, data)
    clash = db.scalar(select(CompletedCourse).where(
        CompletedCourse.profile_id == profile.profile_id,
        CompletedCourse.course_id == course.course_id,
        CompletedCourse.semester == semester,
        CompletedCourse.record_id != record.record_id,
    ))
    if clash is not None:
        raise field_error("semester", "You already have a record for this course in this semester")
    record.course_id = course.course_id
    record.semester = semester
    record.letter_grade = grade
    db.commit()
    return records_out(db, profile)


@router.delete("/{record_id}")
def remove_record(record_id: int, user: User = Depends(require_student), db: Session = Depends(get_db)):
    profile = user.profile
    record = db.get(CompletedCourse, record_id)
    if profile is None or record is None or record.profile_id != profile.profile_id:
        raise HTTPException(status_code=404, detail="Record not found")
    db.delete(record)
    db.commit()
    return records_out(db, profile)
