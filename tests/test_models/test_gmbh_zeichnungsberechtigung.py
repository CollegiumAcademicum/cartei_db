from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from cartei_db.base import EntityHistory
from cartei_db.models import Tenant, GmbhZeichnungsberechtigung


@pytest.fixture
def tenant(session):
    t = Tenant(first_name="Erika", last_name="Mustermann", email="erika-zb@example.com")
    session.add(t)
    session.flush()
    return t


def test_zeichnungsberechtigung_open_ended(session, tenant):
    z = GmbhZeichnungsberechtigung(tenant_id=tenant.id, starts_on=date(2026, 1, 1))
    session.add(z)
    session.flush()
    assert session.get(GmbhZeichnungsberechtigung, z.id).ends_on is None


def test_zeichnungsberechtigung_requires_tenant(session):
    with pytest.raises(IntegrityError):
        with session.begin_nested():
            session.add(GmbhZeichnungsberechtigung(tenant_id=999999, starts_on=date(2026, 1, 1)))
            session.flush()


def test_zeichnungsberechtigung_term_order(session, tenant):
    with pytest.raises(IntegrityError):
        with session.begin_nested():
            session.add(GmbhZeichnungsberechtigung(tenant_id=tenant.id, starts_on=date(2026, 6, 1),
                                               ends_on=date(2026, 5, 31)))
            session.flush()


def test_zeichnungsberechtigung_is_historized(session, tenant):
    z = GmbhZeichnungsberechtigung(tenant_id=tenant.id, starts_on=date(2026, 1, 1))
    session.add(z)
    session.flush()
    z.ends_on = date(2026, 12, 31)
    session.flush()
    snaps = session.scalars(select(EntityHistory).where(
        EntityHistory.entity_type == "gmbh_zeichnungsberechtigung", EntityHistory.entity_id == z.id,
    )).all()
    assert len(snaps) == 1 and snaps[0].snapshot["ends_on"] is None
