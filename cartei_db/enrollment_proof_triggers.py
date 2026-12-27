"""Immutable file for enrollment_proof. The uploaded PDF (file_data, file_name)
is fixed once the row exists; every other column (verification, type,
valid_until, review flags) stays editable. A different file is a new proof
row. This is also what makes excluding file_data from entity_history safe.
The trigger fires for the table owner too, so the invariant holds regardless
of connecting role. SQL is shared by the Alembic migration and the test
conftest."""

TABLE = "enrollment_proof"

_FUNCTION = """
CREATE OR REPLACE FUNCTION enrollment_proof_file_immutable() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'TRUNCATE' THEN
        RAISE EXCEPTION 'enrollment_proof rows may not be truncated';
    END IF;
    IF NEW.file_data IS DISTINCT FROM OLD.file_data
       OR NEW.file_name IS DISTINCT FROM OLD.file_name THEN
        RAISE EXCEPTION 'enrollment_proof % file is immutable; upload a new proof instead', OLD.id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SET search_path = pg_catalog;
"""


def enrollment_proof_file_immutable_sql() -> list[str]:
    return [
        _FUNCTION,
        f"CREATE OR REPLACE TRIGGER {TABLE}_file_immutable "
        f"BEFORE UPDATE OF file_data, file_name ON {TABLE} "
        f"FOR EACH ROW EXECUTE FUNCTION enrollment_proof_file_immutable();",
        f"CREATE OR REPLACE TRIGGER {TABLE}_no_truncate "
        f"BEFORE TRUNCATE ON {TABLE} "
        f"FOR EACH STATEMENT EXECUTE FUNCTION enrollment_proof_file_immutable();",
    ]


def drop_enrollment_proof_file_immutable_sql() -> list[str]:
    return [
        f"DROP TRIGGER IF EXISTS {TABLE}_no_truncate ON {TABLE}",
        f"DROP TRIGGER IF EXISTS {TABLE}_file_immutable ON {TABLE}",
        "DROP FUNCTION IF EXISTS enrollment_proof_file_immutable()",
    ]
