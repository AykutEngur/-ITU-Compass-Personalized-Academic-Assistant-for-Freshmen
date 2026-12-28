from datetime import datetime
from sqlalchemy import String, Integer, ForeignKey, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models import now_utc


class Conversation(Base):
    __tablename__ = "conversations"

    conversation_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), index=True)
    title: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    last_activity: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    messages: Mapped[list["Message"]] = relationship(
        cascade="all, delete-orphan", order_by="Message.message_id", back_populates="conversation"
    )


class Message(Base):
    __tablename__ = "messages"

    message_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.conversation_id"), index=True)
    sender: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text)
    evidence_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    citations: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    conversation: Mapped[Conversation] = relationship(back_populates="messages")
    citation_rows: Mapped[list["Citation"]] = relationship(cascade="all, delete-orphan", back_populates="message")


class Citation(Base):
    """CITATION entity of the data model: one row per cited document page of a supported answer."""
    __tablename__ = "citations"

    citation_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    message_id: Mapped[int] = mapped_column(ForeignKey("messages.message_id"), index=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("source_documents.document_id"))
    page_number: Mapped[int] = mapped_column(Integer)
    citation_number: Mapped[int] = mapped_column(Integer)

    message: Mapped[Message] = relationship(back_populates="citation_rows")
