"""Immutability enforcement for entity_history (same pattern as
clearance_triggers). The audit trail of every Historized table is written by
audit_history() and must never be rewritten: no UPDATE, DELETE or TRUNCATE, for
every role including the owner. A migration that legitimately has to touch
history rows (e.g. renaming an audited table) wraps its UPDATE in
ALTER TABLE entity_history DISABLE/ENABLE TRIGGER entity_history_immutable.
SQL is shared by the Alembic migration and the test conftest."""

TABLE = "entity_history"

_FUNCTION = """
CREATE OR REPLACE FUNCTION entity_history_immutable() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'entity_history rows are append-only (no update, delete or truncate)';
END;
$$ LANGUAGE plpgsql SET search_path = pg_catalog;
"""


def entity_history_immutable_sql() -> list[str]:
    return [
        _FUNCTION,
        f"CREATE OR REPLACE TRIGGER {TABLE}_immutable "
        f"BEFORE UPDATE OR DELETE ON {TABLE} "
        f"FOR EACH ROW EXECUTE FUNCTION entity_history_immutable();",
        # Row triggers don't fire on TRUNCATE.
        f"CREATE OR REPLACE TRIGGER {TABLE}_no_truncate "
        f"BEFORE TRUNCATE ON {TABLE} "
        f"FOR EACH STATEMENT EXECUTE FUNCTION entity_history_immutable();",
    ]


def drop_entity_history_immutable_sql() -> list[str]:
    return [
        f"DROP TRIGGER IF EXISTS {TABLE}_no_truncate ON {TABLE}",
        f"DROP TRIGGER IF EXISTS {TABLE}_immutable ON {TABLE}",
        "DROP FUNCTION IF EXISTS entity_history_immutable()",
    ]
