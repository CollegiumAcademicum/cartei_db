"""audit integrity: enrollment_proof history + immutable file, immutable entity_history

Revision ID: a00cb8d978fe
Revises: a3c5e7f9b1d2
Create Date: 2026-12-02 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

from cartei_db.base import (
    AUDIT_FUNCTION_SQL, create_audit_trigger_sql, drop_audit_trigger_sql,
)
from cartei_db.enrollment_proof_triggers import (
    drop_enrollment_proof_file_immutable_sql, enrollment_proof_file_immutable_sql,
)
from cartei_db.history_triggers import (
    drop_entity_history_immutable_sql, entity_history_immutable_sql,
)

# revision identifiers, used by Alembic.
revision: str = 'a00cb8d978fe'
down_revision: Union[str, Sequence[str], None] = 'a3c5e7f9b1d2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# audit_history() as of b7c1e2d3f4a5 (SECURITY INVOKER), restored on downgrade.
_OLD_AUDIT_FUNCTION_SQL = """
CREATE OR REPLACE FUNCTION audit_history() RETURNS trigger AS $$
DECLARE
    snap jsonb;
    new_snap jsonb;
    col  text;
BEGIN
    snap := to_jsonb(OLD);
    IF TG_OP = 'UPDATE' THEN new_snap := to_jsonb(NEW); END IF;
    FOREACH col IN ARRAY coalesce(TG_ARGV, '{}') LOOP
        snap := snap - col;
        new_snap := new_snap - col;
    END LOOP;
    -- An UPDATE that only touches excluded columns (e.g. tenant.email_refreshed_at,
    -- bumped on every email cache refresh) is not history-worthy.
    IF TG_OP = 'UPDATE' AND snap = new_snap THEN
        RETURN NULL;
    END IF;
    INSERT INTO entity_history(entity_type, entity_id, snapshot, changed_at, changed_by, change_source)
    VALUES (
        TG_TABLE_NAME, OLD.id, snap, now(),
        coalesce(current_setting('cartei.changed_by', true), 'system'),
        coalesce(current_setting('cartei.change_source', true), 'SERVICE')
    );
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;
"""


def upgrade() -> None:
    """cartei_db#25: enrollment_proof is updated in place by CArtei and the
    cartei_vision worker, so it gets an audit trigger (file_data excluded). The
    vision role has no INSERT on entity_history, so audit_history() becomes
    SECURITY DEFINER. Its file (file_data, file_name) becomes immutable, which
    is what makes leaving file_data out of history safe. cartei_db#27:
    entity_history itself becomes append-only. No backfill: existing proofs
    simply have no prior history."""
    op.execute(AUDIT_FUNCTION_SQL)
    op.execute(create_audit_trigger_sql('enrollment_proof', {'file_data'}))
    for stmt in enrollment_proof_file_immutable_sql():
        op.execute(stmt)
    for stmt in entity_history_immutable_sql():
        op.execute(stmt)


def downgrade() -> None:
    for stmt in drop_entity_history_immutable_sql():
        op.execute(stmt)
    for stmt in drop_enrollment_proof_file_immutable_sql():
        op.execute(stmt)
    op.execute(drop_audit_trigger_sql('enrollment_proof'))
    op.execute(_OLD_AUDIT_FUNCTION_SQL)
