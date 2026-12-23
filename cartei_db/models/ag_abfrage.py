from datetime import date
from typing import Optional
from sqlalchemy import CheckConstraint, Date, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from cartei_db.base import Base, Historized


class AGAbfrage(Historized, Base):
    __tablename__ = "ag_abfrage"
    __table_args__ = (
        CheckConstraint("date <= ends_at AND ends_at <= grace_ends_at", name="ag_abfrage_date_order"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    label: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    ends_at: Mapped[date] = mapped_column(Date, nullable=False)
    grace_ends_at: Mapped[date] = mapped_column(Date, nullable=False)
