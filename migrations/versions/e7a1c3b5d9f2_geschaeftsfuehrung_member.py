"""geschaeftsfuehrung_member

Revision ID: e7a1c3b5d9f2
Revises: a1d9c4e7b2f3
Create Date: 2026-11-29 22:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from cartei_db.base import create_audit_trigger_sql, drop_audit_trigger_sql

# revision identifiers, used by Alembic.
revision: str = 'e7a1c3b5d9f2'
down_revision: Union[str, Sequence[str], None] = 'a1d9c4e7b2f3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Members of the GmbH Geschäftsführung with their terms; future source of
    the names at the bottom of official documents. New table, no backfill."""
    op.create_table(
        'geschaeftsfuehrung_member',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('starts_on', sa.Date(), nullable=False),
        sa.Column('ends_on', sa.Date(), nullable=True),
        sa.CheckConstraint(
            'ends_on IS NULL OR ends_on >= starts_on',
            name='geschaeftsfuehrung_member_term_order',
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.execute(create_audit_trigger_sql('geschaeftsfuehrung_member'))


def downgrade() -> None:
    op.execute(drop_audit_trigger_sql('geschaeftsfuehrung_member'))
    op.drop_table('geschaeftsfuehrung_member')
