"""user_session login history: ended_at + end_reason

Revision ID: f4b6d8e0a2c5
Revises: e8a2c4d6f1b3
Create Date: 2026-12-02 15:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f4b6d8e0a2c5'
down_revision: Union[str, Sequence[str], None] = 'e8a2c4d6f1b3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_REASON = sa.Enum('LOGOUT', 'REVOKED', 'EXPIRED', name='sessionendreason')


def upgrade() -> None:
    """CArtei#45: ended sessions are kept as login history instead of deleted.
    Both columns nullable, no backfill: existing rows are the currently active
    sessions (ended ones were deleted until now)."""
    _REASON.create(op.get_bind())
    op.add_column('user_session', sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('user_session', sa.Column('end_reason', _REASON, nullable=True))
    op.create_check_constraint(
        'user_session_end_complete', 'user_session', '(ended_at IS NULL) = (end_reason IS NULL)'
    )


def downgrade() -> None:
    # History rows would look active without their end columns; drop them first.
    op.execute("DELETE FROM user_session WHERE ended_at IS NOT NULL")
    op.drop_constraint('user_session_end_complete', 'user_session', type_='check')
    op.drop_column('user_session', 'end_reason')
    op.drop_column('user_session', 'ended_at')
    _REASON.drop(op.get_bind())
