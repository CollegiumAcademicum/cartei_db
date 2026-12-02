from datetime import datetime, timezone

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from cartei_db.base import EntityHistory


def _row():
    return EntityHistory(
        entity_type="room", entity_id=1, snapshot={"name": "x"},
        changed_at=datetime(2026, 12, 2, 9, 0, tzinfo=timezone.utc),
        changed_by="system", change_source="SERVICE",
    )


def test_insert_is_allowed(session):
    h = _row()
    session.add(h)
    session.flush()
    assert session.get(EntityHistory, h.id).snapshot == {"name": "x"}


def test_update_is_rejected(session):
    h = _row()
    session.add(h)
    session.flush()
    h.changed_by = "someone_else"
    with pytest.raises(DBAPIError):
        session.flush()


def test_delete_is_rejected(session):
    h = _row()
    session.add(h)
    session.flush()
    session.delete(h)
    with pytest.raises(DBAPIError):
        session.flush()


def test_truncate_is_rejected(session):
    with pytest.raises(DBAPIError):
        session.execute(text("TRUNCATE entity_history"))
