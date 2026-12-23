"""CArtei#251: these writes used to leave no entity_history row."""
from datetime import date, datetime, timezone

from sqlalchemy import select

from cartei_db.base import EntityHistory
from cartei_db.enums import RoomDamageLine
from cartei_db.models.ag_abfrage import AGAbfrage
from cartei_db.models.room_damage import RoomDamage

from tests.test_models.test_damage import fixtures  # noqa: F401  (building/wg/room/tenant)


def _history(session, entity_type, entity_id):
    return session.scalars(select(EntityHistory).where(
        EntityHistory.entity_type == entity_type, EntityHistory.entity_id == entity_id,
    ).order_by(EntityHistory.id)).all()


def test_deleting_an_abfrage_is_recorded(session):
    a = AGAbfrage(date=date(2026, 3, 1), label="Abfrage 2026-1",
                  ends_at=date(2026, 3, 31), grace_ends_at=date(2026, 4, 7))
    session.add(a)
    session.flush()
    session.delete(a)
    session.flush()
    [h] = _history(session, "ag_abfrage", a.id)
    assert h.snapshot["label"] == "Abfrage 2026-1"


def test_damage_reopen_keeps_who_fixed_it_and_not_the_photo(session, fixtures):  # noqa: F811
    t = fixtures["tenant"]
    d = RoomDamage(room_id=fixtures["room"].id, line=RoomDamageLine.WAND_LOECHER,
                   created_at=datetime(2026, 8, 22, tzinfo=timezone.utc), created_by_id=t.id,
                   photo_name="loch.jpg", photo_data=b"\xff\xd8jpg")
    session.add(d)
    session.flush()
    d.fixed_at, d.fixed_by_id = datetime(2026, 9, 1, tzinfo=timezone.utc), t.id
    session.flush()
    d.fixed_at, d.fixed_by_id = None, None  # reopened
    session.flush()
    fixed, reopened = _history(session, "room_damage", d.id)
    assert fixed.snapshot["fixed_by_id"] is None
    assert reopened.snapshot["fixed_by_id"] == t.id   # who had fixed it survives the reopen
    assert "photo_data" not in reopened.snapshot and reopened.snapshot["photo_name"] == "loch.jpg"


def test_building_and_wg_edits_are_recorded(session, fixtures):  # noqa: F811
    wg = fixtures["wg"]
    wg.name = "WG 1a"
    session.flush()
    [h] = _history(session, "wg", wg.id)
    assert h.snapshot["name"] == "WG 1"
