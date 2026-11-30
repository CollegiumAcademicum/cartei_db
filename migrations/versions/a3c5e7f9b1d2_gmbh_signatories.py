"""GmbH signatories: GF member tenant link + zeichnungsberechtigung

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


def upgrade() -> None:
    """Who may sign for the GmbH (CArtei#164): Geschäftsführung members linked to
    their tenant, plus a term table of further authorized signatories. Additive:
    existing GF rows keep tenant_id NULL until linked in the editor."""
    op.add_column('geschaeftsfuehrung_member',
                  sa.Column('tenant_id', sa.Integer(), nullable=True))
    op.create_foreign_key('geschaeftsfuehrung_member_tenant_id_fkey', 'geschaeftsfuehrung_member',
                          'tenant', ['tenant_id'], ['id'])
    op.create_table(
        'zeichnungsberechtigung',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('tenant_id', sa.Integer(), nullable=False),
        sa.Column('starts_on', sa.Date(), nullable=False),
        sa.Column('ends_on', sa.Date(), nullable=True),
        sa.CheckConstraint('ends_on IS NULL OR ends_on >= starts_on',
                           name='zeichnungsberechtigung_term_order'),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenant.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.execute(create_audit_trigger_sql('zeichnungsberechtigung'))


def downgrade() -> None:
    op.execute(drop_audit_trigger_sql('zeichnungsberechtigung'))
    op.drop_table('zeichnungsberechtigung')
    op.drop_constraint('geschaeftsfuehrung_member_tenant_id_fkey', 'geschaeftsfuehrung_member',
                       type_='foreignkey')
    op.drop_column('geschaeftsfuehrung_member', 'tenant_id')
