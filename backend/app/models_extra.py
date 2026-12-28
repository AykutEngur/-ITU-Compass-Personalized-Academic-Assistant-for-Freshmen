from datetime import date, datetime
from sqlalchemy import String, Integer, ForeignKey, Date, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models import Department, now_utc


class FacultyProfile(Base):
    __tablename__ = "faculty_profiles"

    faculty_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    title: Mapped[str] = mapped_column(String(50))
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.department_id"))
    research_areas: Mapped[str] = mapped_column(Text)
    publications: Mapped[str] = mapped_column(Text, default="[]")
    official_url: Mapped[str] = mapped_column(String(500))
    last_verified_at: Mapped[date] = mapped_column(Date)

    department: Mapped[Department] = relationship()


class SavedItem(Base):
    __tablename__ = "saved_items"

    saved_item_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), index=True)
    item_type: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(200))
    data: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)


class AcademicEvent(Base):
    __tablename__ = "academic_events"

    event_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    source_document_id: Mapped[int | None] = mapped_column(ForeignKey("source_documents.document_id"), nullable=True)
    link: Mapped[str | None] = mapped_column(String(500), nullable=True)
