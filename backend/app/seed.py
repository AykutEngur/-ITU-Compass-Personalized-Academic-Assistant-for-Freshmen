from sqlalchemy import select

from app.config import ADMIN_EMAIL, ADMIN_PASSWORD
from app.database import SessionLocal
from app.models import Department, User
from app.security import hash_password

DEPARTMENTS = [
    ("YAP", "AI and Data Engineering"),
    ("SIB", "Cyber Security Engineering"),
    ("SBL", "Information Systems Engineering (SUNY) · ITU terms only"),
    ("ISE", "Information Systems Engineering · sample plan"),
    ("BLG", "Computer Engineering"),
    ("EHB", "Electronics and Communication Engineering"),
    ("END", "Industrial Engineering"),
    ("MAK", "Mechanical Engineering"),
    ("INS", "Civil Engineering"),
    ("FIZ", "Physics Engineering"),
    ("MAT", "Mathematical Engineering"),
]


def seed(db):
    for code, name in DEPARTMENTS:
        if db.scalar(select(Department).where(Department.code == code)) is None:
            db.add(Department(code=code, name=name))
    db.commit()

    if db.scalar(select(User).where(User.email == ADMIN_EMAIL.lower())) is None:
        db.add(User(
            email=ADMIN_EMAIL.lower(),
            password_hash=hash_password(ADMIN_PASSWORD),
            display_name="Admin",
            role="ADMIN",
        ))
    db.commit()


def run():
    db = SessionLocal()
    try:
        seed(db)
    finally:
        db.close()
