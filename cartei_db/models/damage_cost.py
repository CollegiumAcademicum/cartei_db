from decimal import Decimal
from typing import Optional

from sqlalchemy import CheckConstraint, Integer, Numeric, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from cartei_db.base import Base, Historized

_VALID_LINES = (
    "'BODEN_FLECKEN', 'BODEN_LOECHER', 'FUSSLEISTE_FLECKEN', "
    "'WAND_FLECKEN', 'WAND_LOECHER', 'WAND_KLEBER', "
    "'TUER_FLECKEN', 'TUER_LOECHER', "
    "'FENSTER_RAHMEN_FLECKEN', 'FENSTER_BANK_FLECKEN', 'FENSTER_KLEBER', "
    "'BETT_FLECKEN', 'BETT_LOECHER', 'MATRATZE_FLECKEN', "
    "'SCHREIBTISCH_FLECKEN', 'SCHREIBTISCH_LOECHER', "
    "'SCHRANK_FLECKEN', 'SCHRANK_LOECHER', 'SONSTIGES', "
    "'KEY_ROOM', 'KEY_MAILBOX'"
)


class DamageCost(Historized, Base):
    """Configurable base deduction cost per room damage line and size (plus key fees).

    `size` is NULL for sizeless items (SONSTIGES, KEY_ROOM, KEY_MAILBOX), matching
    `room_damage.size` so lookups require no coalesce.
    """

    __tablename__ = "damage_cost"
    __table_args__ = (
        UniqueConstraint(
            "line", "size",
            name="uq_damage_cost_line_size",
            postgresql_nulls_not_distinct=True,
        ),
        CheckConstraint("base_cost >= 0", name="ck_damage_cost_nonneg"),
        CheckConstraint(f"line IN ({_VALID_LINES})", name="ck_damage_cost_line"),
        CheckConstraint(
            "size IS NULL OR size IN ('LT1', 'MID', 'GT')",
            name="ck_damage_cost_size",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    line: Mapped[str] = mapped_column(Text, nullable=False)
    size: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    base_cost: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, server_default="0"
    )
