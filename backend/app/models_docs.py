from datetime import date, datetime
from sqlalchemy import String, Integer, ForeignKey, Date, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models import Department, now_utc


class SourceDocument(Base):
    __tablename__ = "source_documents"

    document_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    document_type: Mapped[str] = mapped_column(String(30))
    version: Mapped[str] = mapped_column(String(50))
    publication_date: Mapped[date] = mapped_column(Date)
    official_url: Mapped[str] = mapped_column(String(500))
    entry_year_from: Mapped[int | None] = mapped_column(Integer, nullable=True)
    entry_year_to: Mapped[int | None] = mapped_column(Integer, nullable=True)
    applicability_scope: Mapped[str] = mapped_column(String(20), default="UNIVERSITY")
    storage_path: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(20), default="UPLOADED")
    failure_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    uploaded_by: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    departments: Mapped[list["DocumentDepartment"]] = relationship(cascade="all, delete-orphan")
    chunks: Mapped[list["DocumentChunk"]] = relationship(cascade="all, delete-orphan")


class DocumentDepartment(Base):
    __tablename__ = "document_departments"

    document_id: Mapped[int] = mapped_column(ForeignKey("source_documents.document_id"), primary_key=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.department_id"), primary_key=True)

    department: Mapped[Department] = relationship()


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    chunk_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("source_documents.document_id"))
    page_number: Mapped[int] = mapped_column(Integer)
    chunk_index: Mapped[int] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(Text)
    embedding: Mapped[str] = mapped_column(Text)

    document: Mapped[SourceDocument] = relationship(back_populates="chunks")
