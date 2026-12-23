from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from cartei_db.base import EntityHistory, changed_by_var
from cartei_db.models import Building, DepositSettlement, Room, Tenant, TenantRoomAssignment, WG


def _make_assignment(session):
    t = Tenant(first_name="Ada", last_name="Muster", email="ada@ca.de")
    b = Building(
        name="Neubau",
        street="Musterstraße 1",
        postal_code="69126",
        city="Heidelberg",
    )
    session.add_all([t, b])
    session.flush()
    wg = WG(building_id=b.id, name="1.01", cluster="1A")
    session.add(wg)
    session.flush()
    r = Room(wg_id=wg.id, name="1.01.1", size_sqm=Decimal("12.00"))
    session.add(r)
    session.flush()
    a = TenantRoomAssignment(
        tenant_id=t.id, room_id=r.id, moved_in=date(2025, 1, 1),
        deposit_amount=Decimal("400.00"),
    )
    session.add(a)
    session.flush()
    return t, a


def test_deposit_settlement_draft_and_settled_snapshot(session):
    t, a = _make_assignment(session)
    s = DepositSettlement(assignment_id=a.id)
    session.add(s)
    session.flush()
    assert s.item_overrides == {}
    assert s.deposit_amount is None
    assert s.calculated_deduction is None

    s.settled_at = datetime(2025, 10, 1, 12, 0, tzinfo=timezone.utc)
    s.settled_by_id = t.id
    s.deposit_amount = Decimal("400.00")
    s.calculated_deduction = Decimal("25.00")
    s.settled_items = [{"key": "damage:1", "base_cost": "25.00"}]
    session.flush()

    history = session.scalars(
        select(EntityHistory).where(
            EntityHistory.entity_type == "deposit_settlement",
            EntityHistory.entity_id == s.id,
        )
    ).all()
    assert len(history) == 1
    assert history[0].snapshot["settled_at"] is None


@pytest.mark.parametrize(
    "bad_fields",
    [
        {"override_deduction": Decimal("-5.00")},
        {"settled_at": datetime(2025, 10, 1, tzinfo=timezone.utc)},
        {
            "settled_at": datetime(2025, 10, 1, tzinfo=timezone.utc),
            "deposit_amount": Decimal("400.00"),
            "calculated_deduction": Decimal("25.00"),
        },  # missing settled_by_id
        {
            "settled_at": datetime(2025, 10, 1, tzinfo=timezone.utc),
            "override_deduction": Decimal("500.00"),
            "deposit_amount": Decimal("400.00"),
            "calculated_deduction": Decimal("400.00"),
        },  # override > deposit_amount
    ],
)
def test_deposit_settlement_check_constraints(session, bad_fields):
    t, a = _make_assignment(session)
    fields = dict(bad_fields)
    if "settled_by_id" not in fields and "settled_at" in fields and "deposit_amount" in fields and len(fields) == 4:
        fields["settled_by_id"] = t.id
    session.add(DepositSettlement(assignment_id=a.id, **fields))
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()
