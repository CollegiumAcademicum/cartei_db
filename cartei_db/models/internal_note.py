from datetime import datetime
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from cartei_db.base import Base
from cartei_db.enums import NoteSourceGroup, NoteSubjectType


def _in(column, enum) -> str:
    return f"{column} IN ({', '.join(repr(e.value) for e in enum)})"


class InternalNote(Base):
    __tablename__ = "internal_note"
    # subject_id is polymorphic (tenant / cluster / wg / room_assignment) and has no
    # FK by design: integrity of the target is app-level, as for every note.
    __table_args__ = (
        CheckConstraint(_in("source_group", NoteSourceGroup), name="internal_note_source_group_valid"),
        CheckConstraint(_in("subject_type", NoteSubjectType), name="internal_note_subject_type_valid"),
        Index("ix_internal_note_subject", "subject_type", "subject_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    source_group: Mapped[str] = mapped_column(String(50), nullable=False)
    subject_type: Mapped[str] = mapped_column(String(50), nullable=False)
    subject_id: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("tenant.id"), nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_by_id: Mapped[int | None] = mapped_column(ForeignKey("tenant.id"), nullable=True)
