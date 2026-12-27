import os
import pytest
from sqlalchemy import create_engine, text

import cartei_db.models  # registers all models in Base.metadata before engine fixture runs
from cartei_db.security import (
    CREATE_VISION_ROLE_SQL, grant_vision_sql, revoke_vision_sql,
)


@pytest.fixture
def su_conn(engine):
    # engine fixture already created all tables; reuse its connection.
    conn = engine.connect()
    yield conn
    conn.close()


def _drop_vision_role(conn) -> None:
    """Drop cartei_vision and all its grants idempotently."""
    for stmt in revoke_vision_sql():
        try:
            conn.execute(text(stmt))
        except Exception:
            conn.rollback()
    conn.execute(text("DROP ROLE IF EXISTS cartei_vision"))
    conn.commit()


def test_role_and_grants_created_then_revoked(su_conn):
    # Clean up any leftover role from a prior aborted run (e.g. left by migration).
    _drop_vision_role(su_conn)

    su_conn.execute(text(CREATE_VISION_ROLE_SQL))
    for stmt in grant_vision_sql():
        su_conn.execute(text(stmt))
    su_conn.commit()

    role = su_conn.execute(text(
        "SELECT 1 FROM pg_roles WHERE rolname = 'cartei_vision'"
    )).scalar()
    assert role == 1

    # UPDATE granted on review_reason, NOT on file_data
    granted = su_conn.execute(text("""
        SELECT column_name FROM information_schema.role_column_grants
        WHERE grantee='cartei_vision' AND table_name='enrollment_proof'
          AND privilege_type='UPDATE'
    """)).scalars().all()
    assert 'review_reason' in granted
    assert 'verified_at' in granted
    assert 'verified_by_id' not in granted
    assert 'file_data' not in granted

    _drop_vision_role(su_conn)


def test_vision_update_is_audited_without_history_grant(su_conn):
    """audit_history() is SECURITY DEFINER: the column-scoped vision role can
    update a proof and its trigger still writes entity_history, although the
    role itself has no INSERT on entity_history (so it cannot forge rows)."""
    _drop_vision_role(su_conn)
    su_conn.execute(text(CREATE_VISION_ROLE_SQL))
    for stmt in grant_vision_sql():
        su_conn.execute(text(stmt))
    su_conn.commit()
    try:
        with su_conn.begin():
            tenant_id = su_conn.execute(text(
                "INSERT INTO tenant (first_name, last_name, email, is_flinta, barrier_free_needed, "
                "mailbox_list_opt_in, soli_miete_wunsch) "
                "VALUES ('Vi', 'Sion', 'v@example.com', false, false, false, 0) RETURNING id"
            )).scalar()
            proof_id = su_conn.execute(text(
                "INSERT INTO enrollment_proof (tenant_id, enrollment_type, file_name, file_data, "
                "uploaded_at, valid_until, needs_human_review) "
                "VALUES (:t, 'STUDY', 'p.pdf', 'x', now(), '2027-03-31', false) RETURNING id"
            ), {"t": tenant_id}).scalar()
            su_conn.execute(text("SET LOCAL ROLE cartei_vision"))
            su_conn.execute(text("SELECT set_config('cartei.changed_by', 'cartei_vision', true)"))
            su_conn.execute(text(
                "UPDATE enrollment_proof SET verified_at = now() WHERE id = :p"), {"p": proof_id})
            with pytest.raises(Exception):
                with su_conn.begin_nested():
                    su_conn.execute(text(
                        "INSERT INTO entity_history (entity_type, entity_id, snapshot, changed_at, "
                        "changed_by, change_source) VALUES ('x', 1, '{}', now(), 'forged', 'HUMAN')"))
            # Low-privilege role must not be able to forge entity_history via a temp-table trigger.
            with pytest.raises(Exception):
                with su_conn.begin_nested():
                    su_conn.execute(text("CREATE TEMP TABLE fake_tenant (id int)"))
                    su_conn.execute(text(
                        "CREATE TRIGGER fake_audit AFTER UPDATE ON pg_temp.fake_tenant "
                        "FOR EACH ROW EXECUTE FUNCTION public.audit_history()"
                    ))
            su_conn.execute(text("RESET ROLE"))
            changed_by = su_conn.execute(text(
                "SELECT changed_by FROM entity_history "
                "WHERE entity_type = 'enrollment_proof' AND entity_id = :p"), {"p": proof_id}).scalar_one()
            assert changed_by == "cartei_vision"
            raise _Rollback
    except _Rollback:
        pass
    finally:
        _drop_vision_role(su_conn)


class _Rollback(Exception):
    pass
