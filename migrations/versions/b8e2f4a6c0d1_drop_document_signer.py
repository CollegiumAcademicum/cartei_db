"""drop unused document_signer

Revision ID: b8e2f4a6c0d1
Revises: a00cb8d978fe
Create Date: 2026-12-02 13:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b8e2f4a6c0d1'
down_revision: Union[str, Sequence[str], None] = 'a00cb8d978fe'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """cartei_db#24: CArtei never writes document_signer (only its dev seed did),
    and the polymorphic table had no FK and no append-only trigger. Refuse to
    drop it if a deployment does hold rows, instead of losing them silently."""
    rows = op.get_bind().execute(sa.text("SELECT count(*) FROM document_signer")).scalar()
    if rows:
        raise RuntimeError(
            f"document_signer has {rows} row(s); export or delete them before dropping the table"
        )
    op.drop_table('document_signer')


def downgrade() -> None:
    """Recreate the table as of 476bc5ba4ef8 (empty)."""
    op.create_table(
        'document_signer',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('document_type', sa.String(length=50), nullable=False),
        sa.Column('document_id', sa.Integer(), nullable=False),
        sa.Column('tenant_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenant.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'document_type', 'document_id', 'tenant_id',
            name='uq_document_signer_doc_tenant',
        ),
    )
