from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from cartei_db.base import Base, Historized


class DepositSettlement(Historized, Base):
    """Deposit settlement (Kautionsabrechnung) for a TenantRoomAssignment.

    While open/draft (`settled_at IS NULL`), only `item_overrides`,
    `override_deduction`, and `note` are stored; the deposit amount comes from
    `tenant_room_assignment.deposit_amount` and deductions are computed live.

    When settled (`settled_at IS NOT NULL`), `deposit_amount`,
    `calculated_deduction`, and `settled_items` are populated as a frozen
    snapshot so later tariff edits or damage fixes never alter a closed
    settlement.
    """

    __tablename__ = "deposit_settlement"
    __table_args__ = (
        CheckConstraint(
            "deposit_amount IS NULL OR deposit_amount >= 0",
            name="ck_deposit_settlement_deposit_nonneg",
        ),
        CheckConstraint(
            "calculated_deduction IS NULL OR calculated_deduction >= 0",
            name="ck_deposit_settlement_calc_nonneg",
        ),
        CheckConstraint(
            "override_deduction IS NULL OR override_deduction >= 0",
            name="ck_deposit_settlement_override_nonneg",
        ),
        CheckConstraint(
            "override_deduction IS NULL OR deposit_amount IS NULL OR override_deduction <= deposit_amount",
            name="ck_deposit_settlement_override_cap",
        ),
        CheckConstraint(
            "(settled_at IS NULL) = (settled_by_id IS NULL)",
            name="ck_deposit_settlement_settled_pair",
        ),
        CheckConstraint(
            "(settled_at IS NULL) = (deposit_amount IS NULL) "
            "AND (settled_at IS NULL) = (calculated_deduction IS NULL)",
            name="ck_deposit_settlement_settled_snapshot",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assignment_id: Mapped[int] = mapped_column(
        ForeignKey("tenant_room_assignment.id"), nullable=False, unique=True
    )
    override_deduction: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    item_overrides: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Snapshot columns — NULL until settled, frozen when settled_at is set.
    settled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    settled_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("tenant.id"), nullable=True)
    deposit_amount: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    calculated_deduction: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    settled_items: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSONB, nullable=True)
