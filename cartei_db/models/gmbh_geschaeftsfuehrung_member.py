from datetime import date
from typing import Optional

from sqlalchemy import CheckConstraint, Date, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from cartei_db.base import Base, Historized


class GmbhGeschaeftsfuehrungMember(Historized, Base):
    """A tenant on the GmbH's Geschäftsführung for a term (gmbh_: other
    Körperschaften have their own boards and signatories). Source of the names
    printed at the bottom of official documents (the tenant's first + last name):
    a document dated D lists the members whose term covers D. Members may sign
    for the GmbH during their term (CArtei#164). ends_on NULL = still in office."""

    __tablename__ = "gmbh_geschaeftsfuehrung_member"
    __table_args__ = (
        CheckConstraint(
            "ends_on IS NULL OR ends_on >= starts_on",
            name="gmbh_geschaeftsfuehrung_member_term_order",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenant.id"), nullable=False, index=True)
    starts_on: Mapped[date] = mapped_column(Date, nullable=False)
    ends_on: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
