from decimal import Decimal
import importlib.util
from pathlib import Path

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError

from cartei_db.base import EntityHistory, changed_by_var
from cartei_db.models import DamageCost


def test_damage_cost_server_default_and_nulls_not_distinct(session):
    row = DamageCost(line="SONSTIGES", size=None)
    session.add(row)
    session.flush()
    assert row.base_cost == Decimal("0.00")

    # Postgres UNIQUE NULLS NOT DISTINCT rejects a second (SONSTIGES, NULL)
    dup = DamageCost(line="SONSTIGES", size=None, base_cost=Decimal("10.00"))
    session.add(dup)
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"line": "WAND_FLECKEN", "size": "LT1", "base_cost": Decimal("-1.00")},
        {"line": "NOT_A_LINE", "size": "LT1", "base_cost": Decimal("10.00")},
        {"line": "WAND_FLECKEN", "size": "HUGE", "base_cost": Decimal("10.00")},
    ],
)
def test_damage_cost_check_constraints(session, kwargs):
    session.add(DamageCost(**kwargs))
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


def test_damage_cost_audit_trigger_fires_on_update(session):
    tok = changed_by_var.set("tester")
    try:
        row = DamageCost(line="WAND_FLECKEN", size="MID", base_cost=Decimal("25.00"))
        session.add(row)
        session.flush()

        row.base_cost = Decimal("30.00")
        session.flush()

        history = session.scalars(
            select(EntityHistory).where(
                EntityHistory.entity_type == "damage_cost",
                EntityHistory.entity_id == row.id,
            )
        ).all()
        assert len(history) == 1
        assert history[0].snapshot["base_cost"] == 25.0
    finally:
        changed_by_var.reset(tok)


def test_deposit_calculator_migration_seed_rows():
    mig_path = (
        Path(__file__).resolve().parents[2]
        / "migrations"
        / "versions"
        / "c8d9e0f1a2b3_deposit_calculator.py"
    )
    spec = importlib.util.spec_from_file_location("deposit_mig", mig_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # 18 sized lines * 3 sizes + SONSTIGES + KEY_ROOM + KEY_MAILBOX = 57 rows
    assert len(mod._SIZED_LINES) == 18
    assert len(mod._SIZE_DEFAULTS) == 3
    assert mod.down_revision == "a1d9c4e7b2f3"
