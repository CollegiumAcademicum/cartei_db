from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from cartei_db.base import EntityHistory
from cartei_db.models import GmbhGeschaeftsfuehrungMember, Tenant


@pytest.fixture
def tid(session):
    t = Tenant(first_name="Erika", last_name="Mustermann", email="erika-gf@example.com")
    session.add(t)
    session.flush()
    return t.id


def test_create_member_open_ended(session, tid):
    m = GmbhGeschaeftsfuehrungMember(tenant_id=tid, starts_on=date(2025, 1, 1))
    session.add(m)
    session.flush()
    assert session.get(GmbhGeschaeftsfuehrungMember, m.id).ends_on is None


def test_ends_on_before_starts_on_rejected(session, tid):
    with pytest.raises(IntegrityError):
        with session.begin_nested():
            session.add(GmbhGeschaeftsfuehrungMember(
                tenant_id=tid, starts_on=date(2025, 6, 1), ends_on=date(2025, 5, 31),
            ))
            session.flush()


def test_single_day_term_allowed(session, tid):
    session.add(GmbhGeschaeftsfuehrungMember(
        tenant_id=tid, starts_on=date(2025, 6, 1), ends_on=date(2025, 6, 1),
    ))
    session.flush()


def test_update_is_historized(session, tid):
    m = GmbhGeschaeftsfuehrungMember(tenant_id=tid, starts_on=date(2024, 3, 1))
    session.add(m)
    session.flush()
    m.ends_on = date(2026, 2, 28)
    session.flush()
    snaps = session.scalars(select(EntityHistory).where(
        EntityHistory.entity_type == "gmbh_geschaeftsfuehrung_member",
        EntityHistory.entity_id == m.id,
    )).all()
    assert len(snaps) == 1
    assert snaps[0].snapshot["ends_on"] is None


def test_member_requires_tenant(session):
    for tenant_id in (None, 999999):
        with pytest.raises(IntegrityError):
            with session.begin_nested():
                session.add(GmbhGeschaeftsfuehrungMember(tenant_id=tenant_id, starts_on=date(2026, 1, 1)))
                session.flush()
