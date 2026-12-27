"""security hardening: pin trigger search_path, guard audit_history schema, add
BEFORE TRUNCATE triggers, revoke PUBLIC TEMP / audit_history EXECUTE, tighten
cartei_vision & ag_abfrage_svc grants.

Revision ID: f3a4b5c6d7e8
Revises: e2f3a4b5c6d7
Create Date: 2026-12-27 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

from cartei_db.ag_membership_triggers import ag_membership_event_immutable_sql
from cartei_db.base import (
    AUDIT_FUNCTION_REVOKE_SQL, AUDIT_FUNCTION_SQL, AUDIT_MASK_FUNCTION_SQL,
)
from cartei_db.clearance_triggers import clearance_event_immutable_sql
from cartei_db.damage_triggers import DAMAGE_TABLES, damage_no_delete_sql
from cartei_db.document_triggers import DOCUMENT_TABLES, document_append_only_sql
from cartei_db.enrollment_proof_triggers import enrollment_proof_file_immutable_sql
from cartei_db.history_triggers import entity_history_immutable_sql
from cartei_db.impersonation_triggers import impersonation_event_immutable_sql

# revision identifiers, used by Alembic.
revision: str = "f3a4b5c6d7e8"
down_revision: Union[str, Sequence[str], None] = "e2f3a4b5c6d7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_NO_TRUNCATE_TABLES = (
    *DOCUMENT_TABLES,
    *DAMAGE_TABLES,
    "impersonation_event",
    "confidentiality_clearance_event",
    "ag_membership_event",
    "enrollment_proof",
)


def upgrade() -> None:
    op.execute(AUDIT_MASK_FUNCTION_SQL)
    op.execute(AUDIT_FUNCTION_SQL)
    op.execute(AUDIT_FUNCTION_REVOKE_SQL)
    op.execute(
        "DO $$ BEGIN "
        "EXECUTE format('REVOKE TEMP ON DATABASE %I FROM PUBLIC', current_database()); "
        "END $$;"
    )

    for stmts in (
        document_append_only_sql(),
        damage_no_delete_sql(),
        impersonation_event_immutable_sql(),
        clearance_event_immutable_sql(),
        ag_membership_event_immutable_sql(),
        entity_history_immutable_sql(),
        enrollment_proof_file_immutable_sql(),
    ):
        for stmt in stmts:
            op.execute(stmt)

    # Tighten existing least-privilege roles if present in this cluster.
    op.execute(
        "DO $$ BEGIN "
        "IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'cartei_vision') THEN "
        "  REVOKE UPDATE (verified_by_id) ON enrollment_proof FROM cartei_vision; "
        "END IF; "
        "IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'ag_abfrage_svc') THEN "
        "  REVOKE ALL ON entity_history FROM ag_abfrage_svc; "
        "END IF; "
        "END $$;"
    )


def downgrade() -> None:
    for table in _NO_TRUNCATE_TABLES:
        op.execute(f"DROP TRIGGER IF EXISTS {table}_no_truncate ON {table}")

    op.execute(
        "DO $$ BEGIN "
        "IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'cartei_vision') THEN "
        "  GRANT UPDATE (verified_by_id) ON enrollment_proof TO cartei_vision; "
        "END IF; "
        "END $$;"
    )
    op.execute("GRANT EXECUTE ON FUNCTION public.audit_history() TO PUBLIC;")
    op.execute(
        "DO $$ BEGIN "
        "EXECUTE format('GRANT TEMP ON DATABASE %I TO PUBLIC', current_database()); "
        "END $$;"
    )
