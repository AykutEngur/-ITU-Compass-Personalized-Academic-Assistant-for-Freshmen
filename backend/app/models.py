from datetime import datetime, timezone
from sqlalchemy import String, Integer, Boolean, DateTime, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def now_utc():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(20), default="STUDENT")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    token_version: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    profile: Mapped["StudentProfile"] = relationship(back_populates="user", uselist=False)


class Department(Base):
    __tablename__ = "departments"

    department_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(10), unique=True)
    name: Mapped[str] = mapped_column(String(150))


class CurriculumVersion(Base):
    __tablename__ = "curriculum_versions"

    curriculum_version_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.department_id"))
    entry_year_from: Mapped[int] = mapped_column(Integer)
    entry_year_to: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_validated: Mapped[bool] = mapped_column(Boolean, default=False)

    department: Mapped[Department] = relationship()


class StudentProfile(Base):
    __tablename__ = "student_profiles"
    __table_args__ = (UniqueConstraint("user_id"),)

    profile_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.department_id"), nullable=True)
    curriculum_version_id: Mapped[int | None] = mapped_column(
        ForeignKey("curriculum_versions.curriculum_version_id"), nullable=True
    )
    entry_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    class_level: Mapped[int | None] = mapped_column(Integer, nullable=True)
    research_interests: Mapped[str | None] = mapped_column(Text, nullable=True)

    user: Mapped[User] = relationship(back_populates="profile")
    department: Mapped[Department | None] = relationship()
    curriculum_version: Mapped[CurriculumVersion | None] = relationship()
