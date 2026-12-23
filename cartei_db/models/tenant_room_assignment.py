from datetime import date
from decimal import Decimal
from typing import Optional
from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column
from cartei_db.base import Base, Historized


class TenantRoomAssignment(Historized, Base):
    __tablename__ = "tenant_room_assignment"
    __history_mask__ = {"deposit_iban"}
    # No overlap constraint per room: two-bed rooms and sublets overlap legitimately.
    # Sublet only one way: is_sublet without a source is fine (main tenant not in CArtei).
    __table_args__ = (
        CheckConstraint("moved_out IS NULL OR moved_out >= moved_in",
                        name="tenant_room_assignment_moved_order"),
        CheckConstraint("key_returned IS NULL OR key_received IS NULL OR key_returned >= key_received",
                        name="tenant_room_assignment_key_order"),
        CheckConstraint("mailbox_key_returned IS NULL OR mailbox_key_received IS NULL "
                        "OR mailbox_key_returned >= mailbox_key_received",
                        name="tenant_room_assignment_mailbox_key_order"),
        CheckConstraint("sublet_of_tenant_id IS NULL OR (is_sublet AND sublet_of_tenant_id <> tenant_id)",
                        name="tenant_room_assignment_sublet_source"),
        CheckConstraint(
            "deposit_amount IS NULL OR deposit_amount >= 0",
            name="ck_assignment_deposit_nonneg",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenant.id"), nullable=False, index=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("room.id"), nullable=False, index=True)
    moved_in: Mapped[date] = mapped_column(Date, nullable=False)
    moved_out: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    mailbox_key_received: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    mailbox_key_returned: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_sublet: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    sublet_of_tenant_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("tenant.id"), nullable=True
    )
    key_received: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    key_returned: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    deposit_iban: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    deposit_amount: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
