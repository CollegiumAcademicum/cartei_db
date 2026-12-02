from typing import Optional
from sqlalchemy import CheckConstraint, Enum as SAEnum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from cartei_db.base import Base, Historized
from cartei_db.enums import AG_NAME_PATTERN, AGStatus


class AGAbfrageResult(Historized, Base):
    __tablename__ = "ag_abfrage_result"
    __table_args__ = (
        UniqueConstraint("abfrage_id", "ag_name", "tenant_id", name="uq_ag_abfrage_result"),
        CheckConstraint(f"ag_name ~ '{AG_NAME_PATTERN}'", name="ag_abfrage_result_ag_name_format"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    abfrage_id: Mapped[int] = mapped_column(ForeignKey("ag_abfrage.id"), nullable=False)
    ag_name: Mapped[str] = mapped_column(String, nullable=False)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenant.id"), nullable=False, index=True)
    status: Mapped[AGStatus] = mapped_column(SAEnum(AGStatus), nullable=False)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
