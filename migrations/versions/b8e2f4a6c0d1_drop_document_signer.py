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


# The only document types CArtei ever wrote signers for (co-signer feature,
# removed 2026-08-17 in CArtei 3a8da36).
_SIGNED_TYPES = ('datenschutz', 'photoerlaubnis', 'vertraulichkeitserklaerung')


def upgrade() -> None:
    """cartei_db#24: CArtei stopped writing document_signer on 2026-08-17 and the
    polymorphic table had no FK and no append-only trigger. Prod holds only
    signers of revoked test uploads from that day; those carry nothing worth
    keeping and are deleted. Anything else makes the migration refuse, instead
    of losing signatures silently."""
    conn = op.get_bind()
    for t in _SIGNED_TYPES:
        conn.execute(sa.text(
            f"DELETE FROM document_signer s USING {t}_document d "
            f"WHERE s.document_type = :t AND s.document_id = d.id AND d.revoked_at IS NOT NULL"
        ), {"t": t})
    rows = conn.execute(sa.text("SELECT count(*) FROM document_signer")).scalar()
    if rows:
        raise RuntimeError(
            f"document_signer has {rows} row(s) for non-revoked documents; "
            "export or delete them before dropping the table"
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
