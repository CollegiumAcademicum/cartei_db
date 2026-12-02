"""mask deposit_iban in entity_history

Revision ID: e8a2c4d6f1b3
Revises: 277eea7c42fc
Create Date: 2026-12-02 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

from cartei_db.base import (
    AUDIT_FUNCTION_SQL, AUDIT_MASK_FUNCTION_SQL, create_audit_trigger_sql,
)

# revision identifiers, used by Alembic.
revision: str = 'e8a2c4d6f1b3'
down_revision: Union[str, Sequence[str], None] = '277eea7c42fc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# audit_history() as of a00cb8d978fe (no mask support), restored on downgrade.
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
$$ LANGUAGE plpgsql
-- Runs as the owner, so least-privilege roles (cartei_vision) that may UPDATE an
-- audited table get their history written without holding INSERT on entity_history.
SECURITY DEFINER SET search_path = pg_catalog, public;
"""


def upgrade() -> None:
    """cartei_db#28: deposit_iban stays in tenant_room_assignment history (changes
    must remain traceable, CArtei#115) but is stored masked ("DE •••• 3000")
    instead of as a full IBAN copy. Change detection still compares the unmasked
    values. Existing snapshots are masked too: the immutability trigger is
    disabled for exactly that UPDATE (the reason history may be rewritten here is
    data minimization, not tampering). Not reversible: the full IBANs are gone."""
    op.execute(AUDIT_MASK_FUNCTION_SQL)
    op.execute(AUDIT_FUNCTION_SQL)
    op.execute(create_audit_trigger_sql('tenant_room_assignment', mask={'deposit_iban'}))
    op.execute("ALTER TABLE entity_history DISABLE TRIGGER entity_history_immutable")
    op.execute(
        "UPDATE entity_history "
        "SET snapshot = jsonb_set(snapshot, '{deposit_iban}', to_jsonb(audit_mask(snapshot ->> 'deposit_iban'))) "
        "WHERE entity_type = 'tenant_room_assignment' AND jsonb_typeof(snapshot -> 'deposit_iban') = 'string'"
    )
    op.execute("ALTER TABLE entity_history ENABLE TRIGGER entity_history_immutable")


def downgrade() -> None:
    """Back to full IBAN snapshots for new changes; already masked ones stay masked."""
    op.execute(create_audit_trigger_sql('tenant_room_assignment'))
    op.execute(_OLD_AUDIT_FUNCTION_SQL)
    op.execute("DROP FUNCTION IF EXISTS audit_mask(text)")
