from datetime import date
from typing import Optional

from sqlalchemy import CheckConstraint, Date, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from cartei_db.base import Base, Historized


class GmbhZeichnungsberechtigung(Historized, Base):
    """A person allowed to sign on behalf of the GmbH for a term without being on
    the Geschäftsführung (CArtei#164). Together with the Geschäftsführung members,
    these are the only valid GmbH signers on documents; the
    check against the signing date is done by CArtei, not the DB (terms get
    corrected retroactively). ends_on NULL = still authorized."""

    __tablename__ = "gmbh_zeichnungsberechtigung"
    __table_args__ = (
        CheckConstraint(
            "ends_on IS NULL OR ends_on >= starts_on",
            name="gmbh_zeichnungsberechtigung_term_order",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenant.id"), nullable=False, index=True)
    starts_on: Mapped[date] = mapped_column(Date, nullable=False)
    ends_on: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
