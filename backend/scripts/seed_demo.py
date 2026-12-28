import copy
import json
import os
from datetime import date
from sqlalchemy import select

from app.database import Base, engine, SessionLocal
from app import models_academic, models_docs, models_chat, models_extra
from app.models import User, Department, CurriculumVersion, StudentProfile
from app.models_academic import Course, CompletedCourse
from app.models_docs import SourceDocument
from app.models_extra import FacultyProfile, AcademicEvent
from app.routers.admin import store_document, save_faculty
from app.security import hash_password
from app.seed import seed as seed_base
from app.services.curriculum import save_curriculum
from app.services.faculty_normalize import FacultyDataError

DATA = os.path.join(os.path.dirname(__file__), "..", "data")

DEMO_PASSWORD = "Demo12345"

CAN_COURSES = [
    ("MAT 103E", "2024 Fall", "BB"), ("PHY 101E", "2024 Fall", "FF"), ("ISE 101", "2024 Fall", "AA"),
    ("BLG 101E", "2024 Fall", "BA"), ("ENG 101", "2024 Fall", "CB"), ("KIM 101E", "2024 Fall", "CC"),
    ("MAT 104E", "2025 Spring", "CB"), ("PHY 101E", "2025 Spring", "CB"), ("ISE 102", "2025 Spring", "BB"),
    ("ENG 102", "2025 Spring", "BB"), ("MAT 281E", "2025 Spring", "DC"),
    ("ISE 201", "2025 Fall", "CC"), ("ISE 211", "2025 Fall", "BA"), ("MAT 271E", "2025 Fall", "CB"), ("ISE 221", "2025 Fall", "DD"),
    ("ISE 315", "2026 Spring", "CC"), ("ISE 302", "2026 Spring", "BB"), ("ISE 222", "2026 Spring", "BA"), ("ISE 231", "2026 Spring", "AA"),
]

EVENTS = [
    ("Fall 2026 midterm week", date(2026, 11, 16), date(2026, 11, 20)),
    ("Fall 2026 final exams", date(2027, 1, 4), date(2027, 1, 16)),
    ("Spring 2027 course registration", date(2027, 2, 2), date(2027, 2, 6)),
    ("Spring 2027 add and drop week", date(2027, 2, 16), date(2027, 2, 20)),
]


def load_json(*parts):
    with open(os.path.join(DATA, *parts), encoding="utf-8") as f:
        return json.load(f)


def seed_curricula(db):
    if db.scalar(select(CurriculumVersion)) is not None:
        return
    curriculum = load_json("curricula", "ise_sample_curriculum.json")
    graduation = load_json("curricula", "ise_sample_graduation.json")
    curriculum["graduation_requirements"] = graduation["graduation_requirements"]
    save_curriculum(db, curriculum)
    newer = copy.deepcopy(curriculum)
    newer["entry_year_from"] = 2026
    newer["entry_year_to"] = None
    save_curriculum(db, newer)


def seed_documents(db, admin):
    if db.scalar(select(SourceDocument)) is not None:
        return
    folder = os.path.join(DATA, "demo_documents")
    if not os.path.exists(os.path.join(folder, "regulation_2023_sample.pdf")):
        from scripts.make_demo_documents import main as make_docs
        make_docs()
    for item in load_json("sources.json")["documents"]:
        with open(os.path.join(folder, item["file"]), "rb") as f:
            file_bytes = f.read()
        form = {k: ("" if v is None else str(v)) for k, v in item.items() if k != "file"}
        store_document(db, admin, form, file_bytes, item["file"])


def seed_faculty(db):
    if db.scalar(select(FacultyProfile)) is not None:
        return
    for raw in load_json("faculty_profiles.json")["profiles"]:
        try:
            save_faculty(db, raw)
        except FacultyDataError as e:
            print("Skipped faculty profile:", e)


def seed_events(db):
    if db.scalar(select(AcademicEvent)) is not None:
        return
    for title, start, end in EVENTS:
        db.add(AcademicEvent(title=title, start_date=start, end_date=end))
    db.commit()


def demo_student(db, email, name):
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, password_hash=hash_password(DEMO_PASSWORD), display_name=name, role="STUDENT")
        user.profile = StudentProfile()
        db.add(user)
        db.commit()
    return user


def seed_students(db):
    demo_student(db, "elif@demo.itucompass.dev", "Elif Yilmaz")
    seed_transcript(db, "can@demo.itucompass.dev", "Can Demir")


def seed_transcript(db, email, name):
    can = demo_student(db, email, name)
    profile = can.profile
    if profile.department_id is not None:
        return
    ise = db.scalar(select(Department).where(Department.code == "ISE"))
    version = db.scalar(select(CurriculumVersion).where(
        CurriculumVersion.department_id == ise.department_id, CurriculumVersion.entry_year_from == 2024))
    profile.department_id = ise.department_id
    profile.entry_year = 2024
    profile.class_level = 3
    profile.research_interests = "data analytics, machine learning in education"
    profile.curriculum_version_id = version.curriculum_version_id
    for code, semester, grade in CAN_COURSES:
        course = db.scalar(select(Course).where(Course.curriculum_version_id == version.curriculum_version_id, Course.course_code == code))
        db.add(CompletedCourse(profile_id=profile.profile_id, course_id=course.course_id, semester=semester, letter_grade=grade))
    db.commit()


def run():
    if engine.dialect.name == "sqlite":
        Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_base(db)
        admin = db.scalar(select(User).where(User.role == "ADMIN"))
        seed_curricula(db)
        if os.environ.get("COMPASS_FIXTURES") == "1":
            seed_documents(db, admin)
            seed_faculty(db)
        if os.environ.get("COMPASS_FIXTURES") == "1":
            seed_events(db)
        seed_students(db)
    finally:
        db.close()


if __name__ == "__main__":
    run()
    print("Demo data is ready.")
    print(f"Student with records: can@demo.itucompass.dev / {DEMO_PASSWORD}")
    print(f"New student (empty profile): elif@demo.itucompass.dev / {DEMO_PASSWORD}")
