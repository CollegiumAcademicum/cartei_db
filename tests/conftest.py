import os
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from cartei_db.base import (
    Base, Historized, AUDIT_FUNCTION_REVOKE_SQL, AUDIT_FUNCTION_SQL,
    AUDIT_MASK_FUNCTION_SQL, create_audit_trigger_sql,
)


@pytest.fixture(scope="session")
def engine():
    # Models are registered in Base.metadata as pytest collects test files.
    # Session-scoped fixture runs after all modules are imported.
    eng = create_engine(os.environ["DATABASE_URL"])
    # Drop first so a crashed prior run's leftover tables/rows can't poison this one.
    Base.metadata.drop_all(eng)
    Base.metadata.create_all(eng)
    with eng.begin() as conn:
        conn.execute(text(AUDIT_MASK_FUNCTION_SQL))
        conn.execute(text(AUDIT_FUNCTION_SQL))
        conn.execute(text(AUDIT_FUNCTION_REVOKE_SQL))
        conn.execute(text(
            "DO $$ BEGIN EXECUTE format('REVOKE TEMP ON DATABASE %I FROM PUBLIC', current_database()); END $$;"
        ))
        for cls in Historized.__subclasses__():
            conn.execute(text(create_audit_trigger_sql(
                cls.__tablename__, cls.__history_exclude__, cls.__history_mask__
            )))
        from cartei_db.document_triggers import document_append_only_sql
        for stmt in document_append_only_sql():
            conn.execute(text(stmt))
        from cartei_db.damage_triggers import damage_no_delete_sql
        for stmt in damage_no_delete_sql():
            conn.execute(text(stmt))
        from cartei_db.impersonation_triggers import impersonation_event_immutable_sql
        for stmt in impersonation_event_immutable_sql():
            conn.execute(text(stmt))
        from cartei_db.clearance_triggers import clearance_event_immutable_sql
        for stmt in clearance_event_immutable_sql():
            conn.execute(text(stmt))
        from cartei_db.ag_membership_triggers import ag_membership_event_immutable_sql
        for stmt in ag_membership_event_immutable_sql():
            conn.execute(text(stmt))
        from cartei_db.history_triggers import entity_history_immutable_sql
        for stmt in entity_history_immutable_sql():
            conn.execute(text(stmt))
        from cartei_db.enrollment_proof_triggers import enrollment_proof_file_immutable_sql
        for stmt in enrollment_proof_file_immutable_sql():
            conn.execute(text(stmt))
    yield eng
    Base.metadata.drop_all(eng)
    with eng.begin() as conn:
        conn.execute(text("DROP FUNCTION IF EXISTS audit_history() CASCADE"))
        conn.execute(text("DROP FUNCTION IF EXISTS audit_mask(text)"))
        conn.execute(text("DROP FUNCTION IF EXISTS damage_no_delete() CASCADE"))
        conn.execute(text("DROP FUNCTION IF EXISTS impersonation_event_immutable() CASCADE"))
        conn.execute(text("DROP FUNCTION IF EXISTS confidentiality_clearance_event_immutable() CASCADE"))
        conn.execute(text("DROP FUNCTION IF EXISTS ag_membership_event_immutable() CASCADE"))
        conn.execute(text("DROP FUNCTION IF EXISTS entity_history_immutable() CASCADE"))
        conn.execute(text("DROP FUNCTION IF EXISTS enrollment_proof_file_immutable() CASCADE"))
    eng.dispose()


@pytest.fixture
def session(engine):
    connection = engine.connect()
    transaction = connection.begin()
    sess = Session(connection, join_transaction_mode="create_savepoint")
    yield sess
    sess.close()
    transaction.rollback()
    connection.close()
