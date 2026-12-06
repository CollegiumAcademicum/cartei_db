"""Drop tenant.no_phone_number: an empty phone now means no number (CArtei#229).

Deploy after CArtei#232 is live — older app images still select this column.

Revision ID: a1c3e5f7b9d2
Revises: f4b6d8e0a2c5
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a1c3e5f7b9d2"
down_revision: Union[str, Sequence[str], None] = "f4b6d8e0a2c5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column("tenant", "no_phone_number")


def downgrade() -> None:
    # The flag is derivable: no number stored means "no phone number".
    op.add_column("tenant", sa.Column("no_phone_number", sa.Boolean(), server_default=sa.false(), nullable=False))
    op.execute("UPDATE tenant SET no_phone_number = true WHERE coalesce(trim(phone), '') = ''")
