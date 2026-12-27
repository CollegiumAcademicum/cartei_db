import contextvars
import re
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Index, Integer, String, event
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session

from cartei_db.enums import ChangeSource

changed_by_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "changed_by", default="system"
)
change_source_var: contextvars.ContextVar[ChangeSource] = contextvars.ContextVar(
    "change_source", default=ChangeSource.SERVICE
)


class Base(DeclarativeBase):
    pass


class EntityHistory(Base):
    __tablename__ = "entity_history"
    __table_args__ = (
        Index("ix_entity_history_type_id", "entity_type", "entity_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entity_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    changed_by: Mapped[str] = mapped_column(String, nullable=False)
    change_source: Mapped[str] = mapped_column(String, nullable=False)


class Historized:
    __history_exclude__: set[str] = set()
    # Logged, but stored masked via audit_mask() (e.g. IBANs): changes stay
    # visible and detectable without full copies in entity_history.
    __history_mask__: set[str] = set()


# Country code + last 4 of an IBAN-like value ("DE •••• 3000"); NULL and '' pass
# through, anything too short to mask meaningfully becomes "••••". CArtei's
# history view masks the live row the same way (app/history.py) - keep in sync.
AUDIT_MASK_FUNCTION_SQL = """
CREATE OR REPLACE FUNCTION audit_mask(v text) RETURNS text AS $$
    SELECT CASE
        WHEN v IS NULL OR v = '' THEN v
        WHEN length(regexp_replace(v, '\\s', '', 'g')) <= 6 THEN '••••'
        ELSE left(regexp_replace(v, '\\s', '', 'g'), 2) || ' •••• '
             || right(regexp_replace(v, '\\s', '', 'g'), 4)
    END
$$ LANGUAGE sql IMMUTABLE SET search_path = pg_catalog;
"""


AUDIT_FUNCTION_SQL = """
CREATE OR REPLACE FUNCTION audit_history() RETURNS trigger AS $$
DECLARE
    snap jsonb;
    new_snap jsonb;
    col  text;
    masked text[] := '{}';
BEGIN
    IF TG_TABLE_SCHEMA <> 'public' THEN
        RAISE EXCEPTION 'audit_history() may only be attached to tables in schema public';
    END IF;
    snap := to_jsonb(OLD);
    IF TG_OP = 'UPDATE' THEN new_snap := to_jsonb(NEW); END IF;
    -- Args: 'col' = excluded, 'mask:col' = stored masked (see audit_mask).
    FOREACH col IN ARRAY coalesce(TG_ARGV, '{}') LOOP
        IF col LIKE 'mask:%' THEN
            masked := masked || substr(col, 6);
        ELSE
            snap := snap - col;
            new_snap := new_snap - col;
        END IF;
    END LOOP;
    -- An UPDATE that only touches excluded columns (e.g. tenant.email_refreshed_at,
    -- bumped on every email cache refresh) is not history-worthy. Masked columns
    -- are compared unmasked, so any change to them is still logged.
    IF TG_OP = 'UPDATE' AND snap = new_snap THEN
        RETURN NULL;
    END IF;
    FOREACH col IN ARRAY masked LOOP
        IF jsonb_typeof(snap -> col) = 'string' THEN
            snap := jsonb_set(snap, ARRAY[col], to_jsonb(public.audit_mask(snap ->> col)));
        END IF;
    END LOOP;
    INSERT INTO public.entity_history(entity_type, entity_id, snapshot, changed_at, changed_by, change_source)
    VALUES (
        TG_TABLE_NAME, OLD.id, snap, now(),
        coalesce(nullif(current_setting('cartei.changed_by', true), ''), 'system'),
        coalesce(nullif(current_setting('cartei.change_source', true), ''), 'SERVICE')
    );
    RETURN NULL;
END;
$$ LANGUAGE plpgsql
-- Runs as the owner, so least-privilege roles (cartei_vision) that may UPDATE an
-- audited table get their history written without holding INSERT on entity_history.
SECURITY DEFINER SET search_path = pg_catalog;
"""

AUDIT_FUNCTION_REVOKE_SQL = "REVOKE ALL ON FUNCTION public.audit_history() FROM PUBLIC;"

_SQL_IDENT_RE = re.compile(r"^[a-z_][a-z0-9_]*$")


def _require_ident(name: str) -> str:
    if not _SQL_IDENT_RE.fullmatch(name):
        raise ValueError(f"Invalid SQL identifier: {name!r}")
    return name


def create_audit_trigger_sql(
    table: str, exclude: set[str] = frozenset(), mask: set[str] = frozenset()
) -> str:
    _require_ident(table)
    args = ", ".join(
        [f"'{_require_ident(c)}'" for c in sorted(exclude)]
        + [f"'mask:{_require_ident(c)}'" for c in sorted(mask)]
    )
    return (
        f"CREATE OR REPLACE TRIGGER {table}_audit AFTER UPDATE OR DELETE ON {table} "
        f"FOR EACH ROW EXECUTE FUNCTION audit_history({args});"
    )


def drop_audit_trigger_sql(table: str) -> str:
    _require_ident(table)
    return f"DROP TRIGGER IF EXISTS {table}_audit ON {table};"


@event.listens_for(Session, "after_begin")
def _set_audit_actor(session, transaction, connection) -> None:
    """Set cartei.changed_by/change_source at transaction start; callers must set
    changed_by_var/change_source_var BEFORE any DB work or the trigger sees system/SERVICE defaults."""
    connection.exec_driver_sql(
        "SELECT set_config('cartei.changed_by', %s, true)", (changed_by_var.get(),)
    )
    connection.exec_driver_sql(
        "SELECT set_config('cartei.change_source', %s, true)",
        (change_source_var.get().value,),
    )
