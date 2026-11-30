"""GmbH signatories: gmbh_ tables, GF members are tenants, zeichnungsberechtigung

Revision ID: a3c5e7f9b1d2
Revises: f2b8d4a6c1e3
Create Date: 2026-11-30 10:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from cartei_db.base import create_audit_trigger_sql, drop_audit_trigger_sql

# revision identifiers, used by Alembic.
revision: str = 'a3c5e7f9b1d2'
down_revision: Union[str, Sequence[str], None] = 'f2b8d4a6c1e3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OLD, GF, ZB = 'geschaeftsfuehrung_member', 'gmbh_geschaeftsfuehrung_member', 'gmbh_zeichnungsberechtigung'

# Exactly one tenant whose "first last" equals the GF entry's free-text name.
_MATCH = """
    SELECT t.id FROM tenant t
    WHERE trim(t.first_name || ' ' || t.last_name) = trim(g.name)
"""


def _rename(old: str, new: str) -> None:
    """Rename a term table with its sequence, constraints, audit trigger and the
    entity_history rows that point at it (the audit log keys on the table name)."""
    op.execute(drop_audit_trigger_sql(old))
    op.rename_table(old, new)
    op.execute(f"ALTER SEQUENCE {old}_id_seq RENAME TO {new}_id_seq")
    op.execute(f"ALTER INDEX {old}_pkey RENAME TO {new}_pkey")
    op.execute(f"ALTER TABLE {new} RENAME CONSTRAINT {old}_term_order TO {new}_term_order")
    op.execute(f"UPDATE entity_history SET entity_type = '{new}' WHERE entity_type = '{old}'")
    op.execute(create_audit_trigger_sql(new))


def upgrade() -> None:
    """Who may sign for the GmbH (CArtei#164). Tables carry gmbh_ (other
    Körperschaften have their own boards). A Geschäftsführung member is now a
    tenant (the printed name comes from the tenant), and gmbh_zeichnungsberechtigung
    holds further authorized signatories.

    Existing GF rows are linked by exact name match ("first last"); a row matching
    no or several tenants aborts the whole upgrade (transactional DDL: nothing
    changes) with the names listed — fix the name or the tenant and rerun."""
    _rename(OLD, GF)

    op.add_column(GF, sa.Column('tenant_id', sa.Integer(), nullable=True))
    op.execute(f"""
        UPDATE {GF} g SET tenant_id = ({_MATCH})
        WHERE (SELECT count(*) FROM ({_MATCH}) m) = 1
    """)
    unmatched = op.get_bind().execute(sa.text(
        f"SELECT name FROM {GF} WHERE tenant_id IS NULL ORDER BY name"
    )).scalars().all()
    if unmatched:
        raise RuntimeError(
            f"{OLD} rows without exactly one tenant named like them "
            f"(first_name + ' ' + last_name): {unmatched}. Rename them in Admin → "
            "Geschäftsführung (or fix the tenant) and rerun the migration."
        )
    op.alter_column(GF, 'tenant_id', nullable=False)
    op.create_foreign_key(f'{GF}_tenant_id_fkey', GF, 'tenant', ['tenant_id'], ['id'])
    op.drop_column(GF, 'name')

    op.create_table(
        ZB,
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('tenant_id', sa.Integer(), nullable=False),
        sa.Column('starts_on', sa.Date(), nullable=False),
        sa.Column('ends_on', sa.Date(), nullable=True),
        sa.CheckConstraint('ends_on IS NULL OR ends_on >= starts_on', name=f'{ZB}_term_order'),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenant.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.execute(create_audit_trigger_sql(ZB))


def downgrade() -> None:
    op.execute(drop_audit_trigger_sql(ZB))
    op.drop_table(ZB)
    op.add_column(GF, sa.Column('name', sa.String(), nullable=True))
    op.execute(f"""
        UPDATE {GF} g
        SET name = (SELECT trim(t.first_name || ' ' || t.last_name) FROM tenant t WHERE t.id = g.tenant_id)
    """)
    op.alter_column(GF, 'name', nullable=False)
    op.drop_constraint(f'{GF}_tenant_id_fkey', GF, type_='foreignkey')
    op.drop_column(GF, 'tenant_id')
    _rename(GF, OLD)
