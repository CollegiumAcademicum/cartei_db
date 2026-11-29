"""building postal address

Revision ID: f2b8d4a6c1e3
Revises: e7a1c3b5d9f2
Create Date: 2026-11-29 23:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'f2b8d4a6c1e3'
down_revision: Union[str, Sequence[str], None] = 'e7a1c3b5d9f2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_ADDRESSES = {
    "Neubau": ("Marie-Clauss-Straße 3", "69126", "Heidelberg"),
    "Altbau": ("Ossip-Mandelstam-Straße 1", "69126", "Heidelberg"),
}


def upgrade() -> None:
    """Postal address per building (flat address on the Wohnungsgeberbescheinigung).
    Added nullable, backfilled for the two seeded houses, then NOT NULL: any
    other building row makes the upgrade fail rather than ship without one."""
    for col, type_ in (('street', sa.String()), ('postal_code', sa.String(length=5)),
                       ('city', sa.String())):
        op.add_column('building', sa.Column(col, type_, nullable=True))
    building = sa.table('building', sa.column('name'), sa.column('street'),
                        sa.column('postal_code'), sa.column('city'))
    for name, (street, postal_code, city) in _ADDRESSES.items():
        op.execute(building.update().where(building.c.name == name)
                   .values(street=street, postal_code=postal_code, city=city))
    for col in ('street', 'postal_code', 'city'):
        op.alter_column('building', col, nullable=False)


def downgrade() -> None:
    for col in ('city', 'postal_code', 'street'):
        op.drop_column('building', col)
