from sqlalchemy import String, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models import CurriculumVersion, StudentProfile


class Course(Base):
    __tablename__ = "courses"
    __table_args__ = (UniqueConstraint("curriculum_version_id", "course_code"),)

    course_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    curriculum_version_id: Mapped[int] = mapped_column(ForeignKey("curriculum_versions.curriculum_version_id"))
    course_code: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(200))
    credits: Mapped[int] = mapped_column(Integer)
    category: Mapped[str] = mapped_column(String(30), default="REQUIRED")
    semester: Mapped[int | None] = mapped_column(Integer, nullable=True)

    curriculum_version: Mapped[CurriculumVersion] = relationship()


class PrerequisiteRule(Base):
    __tablename__ = "prerequisite_rules"

    rule_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.course_id"))
    required_course_id: Mapped[int] = mapped_column(ForeignKey("courses.course_id"))
    min_grade: Mapped[str] = mapped_column(String(2), default="DD")

    course: Mapped[Course] = relationship(foreign_keys=[course_id])
    required_course: Mapped[Course] = relationship(foreign_keys=[required_course_id])


class GraduationRequirement(Base):
    __tablename__ = "graduation_requirements"

    requirement_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    curriculum_version_id: Mapped[int] = mapped_column(ForeignKey("curriculum_versions.curriculum_version_id"))
    requirement_type: Mapped[str] = mapped_column(String(30))
    category: Mapped[str | None] = mapped_column(String(30), nullable=True)
    required_credits: Mapped[int | None] = mapped_column(Integer, nullable=True)
    required_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    course_id: Mapped[int | None] = mapped_column(ForeignKey("courses.course_id"), nullable=True)
    description: Mapped[str | None] = mapped_column(String(200), nullable=True)

    course: Mapped[Course | None] = relationship()


class CompletedCourse(Base):
    __tablename__ = "completed_courses"

    record_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("student_profiles.profile_id"))
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.course_id"))
    semester: Mapped[str] = mapped_column(String(20))
    letter_grade: Mapped[str] = mapped_column(String(2))

    course: Mapped[Course] = relationship()
    profile: Mapped[StudentProfile] = relationship()
