"""DB-level invariants (cartei_db#26): CHECK and UNIQUE constraints that hold
regardless of which client writes."""
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from cartei_db.models.ag_abfrage import AGAbfrage
from cartei_db.models.building import Building
from cartei_db.models.room import Room
from cartei_db.models.tenant import Tenant
from cartei_db.models.tenant_room_assignment import TenantRoomAssignment
from cartei_db.models.uebergabe import Uebergabe
from cartei_db.models.wg import WG


@pytest.fixture
def wg(session):
    b = Building(name="NB_INV", street="Teststraße 1", postal_code="69126", city="Heidelberg")
    session.add(b); session.flush()
    w = WG(building_id=b.id, name="9.01")
    session.add(w); session.flush()
    return w


def _room(wg, name="9.01.1", size="11.00"):
    return Room(wg_id=wg.id, name=name, size_sqm=Decimal(size),
                has_mattress=False, has_bed=False, has_table=False,
                has_closet=False, freifinanziert=False)


@pytest.fixture
def room(session, wg):
    r = _room(wg)
    session.add(r); session.flush()
    return r


def _tenant(session, uid):
    t = Tenant(first_name="In", last_name="Variant", email=f"{uid}@example.com",
               intranet_username=uid, intranet_uuid=uuid.uuid4(),
               is_flinta=False, barrier_free_needed=False,
               mailbox_list_opt_in=False, soli_miete_wunsch=Decimal("0"))
    session.add(t); session.flush()
    return t


def _assignment(tenant, room, **kw):
    return TenantRoomAssignment(**{
        "tenant_id": tenant.id, "room_id": room.id, "moved_in": date(2026, 4, 1),
        "is_sublet": False, **kw,
    })


def _rejects(session, obj):
    session.add(obj)
    with pytest.raises(IntegrityError):
        session.flush()


# tenant_room_assignment

def test_assignment_valid_edge_values_pass(session, room):
    t, main = _tenant(session, "inv_a"), _tenant(session, "inv_main")
    session.add_all([
        _assignment(t, room, moved_out=date(2026, 4, 1), key_received=date(2026, 4, 1),
                    key_returned=date(2026, 4, 1), mailbox_key_returned=date(2026, 4, 2)),
        _assignment(t, room, is_sublet=True, sublet_of_tenant_id=main.id),
        _assignment(t, room, is_sublet=True),  # main tenant not in CArtei
        # Overlapping tenancies in one room are legitimate (two beds, sublets).
        _assignment(main, room, moved_in=date(2026, 3, 1)),
    ])
    session.flush()


@pytest.mark.parametrize("kw", [
    {"moved_out": date(2026, 3, 31)},
    {"key_received": date(2026, 4, 2), "key_returned": date(2026, 4, 1)},
    {"mailbox_key_received": date(2026, 4, 2), "mailbox_key_returned": date(2026, 4, 1)},
])
def test_assignment_date_order(session, room, kw):
    _rejects(session, _assignment(_tenant(session, "inv_b"), room, **kw))


def test_sublet_source_requires_is_sublet(session, room):
    main = _tenant(session, "inv_main2")
    _rejects(session, _assignment(_tenant(session, "inv_c"), room, sublet_of_tenant_id=main.id))


def test_no_sublet_from_self(session, room):
    t = _tenant(session, "inv_d")
    _rejects(session, _assignment(t, room, is_sublet=True, sublet_of_tenant_id=t.id))


# uebergabe

def test_uebergabe_needs_a_side(session, room):
    insp = _tenant(session, "inv_insp")
    _rejects(session, Uebergabe(
        room_id=room.id, conducted_by_id=insp.id,
        conducted_at=datetime(2026, 4, 1, 10, 0, tzinfo=timezone.utc)))


# ag_abfrage

@pytest.mark.parametrize("d, ends, grace", [
    (date(2026, 5, 2), date(2026, 5, 1), date(2026, 5, 3)),
    (date(2026, 5, 1), date(2026, 5, 3), date(2026, 5, 2)),
])
def test_abfrage_date_order(session, d, ends, grace):
    _rejects(session, AGAbfrage(date=d, ends_at=ends, grace_ends_at=grace))


def test_abfrage_same_day_passes(session):
    session.add(AGAbfrage(date=date(2026, 5, 1), ends_at=date(2026, 5, 1), grace_ends_at=date(2026, 5, 1)))
    session.flush()


# room / wg

def test_room_size_zero_is_placeholder_but_negative_rejected(session, wg):
    session.add(_room(wg, "9.01.0", "0.00")); session.flush()
    _rejects(session, _room(wg, "9.01.9", "-1.00"))


def test_room_name_unique_per_wg(session, wg, room):
    _rejects(session, _room(wg, room.name))


def test_wg_name_unique_per_building(session, wg):
    _rejects(session, WG(building_id=wg.building_id, name=wg.name))


# categorical text columns (cartei_db#29)

def _note(author, **kw):
    from cartei_db.models.internal_note import InternalNote
    return InternalNote(**{
        "body": "x", "source_group": "mietverwaltung", "subject_type": "tenant",
        "subject_id": author.id, "created_at": datetime(2026, 12, 2, 9, 0, tzinfo=timezone.utc),
        "created_by_id": author.id, **kw,
    })


@pytest.mark.parametrize("source_group, subject_type", [
    ("mietverwaltung", "tenant"), ("clustersprechende", "cluster"),
    ("clustersprechende", "wg"), ("belegung", "room_assignment"),
])
def test_note_known_categories_pass(session, source_group, subject_type):
    a = _tenant(session, f"inv_note_{source_group}_{subject_type}")
    session.add(_note(a, source_group=source_group, subject_type=subject_type))
    session.flush()


@pytest.mark.parametrize("kw", [{"source_group": "Mietverwaltung"}, {"subject_type": "room"}])
def test_note_unknown_category_rejected(session, kw):
    _rejects(session, _note(_tenant(session, "inv_note_bad"), **kw))


def test_enums_match_cartei_usage():
    # CArtei writes these; the CHECK is built from the enums, so they must list them.
    from cartei_db.enums import NoteSourceGroup, NoteSubjectType
    assert {g.value for g in NoteSourceGroup} == {"mietverwaltung", "clustersprechende", "belegung"}
    assert {t.value for t in NoteSubjectType} == {"tenant", "cluster", "wg", "room_assignment"}


@pytest.mark.parametrize("name, ok", [
    ("ag.it", True), ("gr.cluster", True), ("in.gemeinschaft", True), ("ag.oeffentlichkeit", True),
    ("ag.", False), ("it", False), ("admins", False), ("AG.it", False), ("ag.IT", False), ("", False),
])
def test_ag_name_format(session, name, ok):
    from cartei_db.enums import AGHealth, AGStatus
    from cartei_db.models.ag_abfrage_health import AGAbfrageHealth
    from cartei_db.models.ag_abfrage_result import AGAbfrageResult
    ab = AGAbfrage(date=date(2026, 5, 1), ends_at=date(2026, 5, 2), grace_ends_at=date(2026, 5, 3))
    session.add(ab); session.flush()
    t = _tenant(session, "inv_ag")
    for obj in (AGAbfrageResult(abfrage_id=ab.id, ag_name=name, tenant_id=t.id, status=AGStatus.AKTIV),
                AGAbfrageHealth(abfrage_id=ab.id, ag_name=name, health=AGHealth.GESUND)):
        if ok:
            session.add(obj); session.flush()
        else:
            with session.begin_nested():
                session.add(obj)
                with pytest.raises(IntegrityError):
                    session.flush()
