"""drop wohnungsgeberbescheinigung_document

Removes the stored signed Wohnungsgeberbescheinigungen. A tenant can print a
blank one and have it signed again, so a stored copy proves nothing; CArtei
keeps generating the unsigned PDF on demand. The rows (with their PDFs) are
dropped deliberately. Downgrade re-creates the empty table, its index and its
append-only trigger, not the data.

Revision ID: d1e2f3a4b5c6
Revises: c8d9e0f1a2b3
Create Date: 2026-12-23 19:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from cartei_db.document_triggers import document_append_only_sql


# revision identifiers, used by Alembic.
revision: str = 'd1e2f3a4b5c6'
down_revision: Union[str, Sequence[str], None] = 'c8d9e0f1a2b3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TABLE = 'wohnungsgeberbescheinigung_document'


def upgrade() -> None:
    # Only this table's trigger: the shared document_append_only() function
    # stays for the other document tables. DROP TABLE takes the index with it.
    op.execute(f"DROP TRIGGER IF EXISTS {_TABLE}_append_only ON {_TABLE}")
    op.drop_table(_TABLE)


def downgrade() -> None:
    op.create_table(_TABLE,
    sa.Column('signed_at', sa.Date(), nullable=False),
    sa.Column('company_signed_by_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('tenant_room_assignment_id', sa.Integer(), nullable=False),
    sa.Column('file_name', sa.String(), nullable=False),
    sa.Column('file_data', sa.LargeBinary(), nullable=False),
    sa.Column('uploaded_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('uploaded_by_id', sa.Integer(), nullable=False),
    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('revoked_by_id', sa.Integer(), nullable=True),
    sa.Column('revoked_note', sa.Text(), nullable=True),
    sa.ForeignKeyConstraint(['company_signed_by_id'], ['tenant.id'], ),
    sa.ForeignKeyConstraint(['revoked_by_id'], ['tenant.id'], ),
    sa.ForeignKeyConstraint(['tenant_room_assignment_id'], ['tenant_room_assignment.id'], ),
    sa.ForeignKeyConstraint(['uploaded_by_id'], ['tenant.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_wohnungsgeberbescheinigung_document_tenant_room_assignment_id'),
                    _TABLE, ['tenant_room_assignment_id'], unique=False)
    for stmt in document_append_only_sql((_TABLE,)):
        op.execute(stmt)
