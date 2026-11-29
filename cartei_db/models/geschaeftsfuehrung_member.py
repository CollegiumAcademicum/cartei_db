from datetime import date
from typing import Optional

from sqlalchemy import CheckConstraint, Date, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from cartei_db.base import Base, Historized


class GeschaeftsfuehrungMember(Historized, Base):
    """A person on the GmbH's Geschäftsführung for a term. Source of the names
    printed at the bottom of official documents: a document dated D lists the
    members whose term covers D. ends_on NULL = still in office."""

    __tablename__ = "geschaeftsfuehrung_member"
    __table_args__ = (
        CheckConstraint(
            "ends_on IS NULL OR ends_on >= starts_on",
            name="geschaeftsfuehrung_member_term_order",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    starts_on: Mapped[date] = mapped_column(Date, nullable=False)
    ends_on: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
