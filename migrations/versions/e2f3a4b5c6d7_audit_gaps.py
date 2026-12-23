"""building, wg, ag_abfrage, room_damage, wg_damage write entity_history

Revision ID: e2f3a4b5c6d7
Revises: d1e2f3a4b5c6
Create Date: 2026-12-23 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

from cartei_db.base import create_audit_trigger_sql, drop_audit_trigger_sql

# revision identifiers, used by Alembic.
revision: str = 'e2f3a4b5c6d7'
down_revision: Union[str, Sequence[str], None] = 'd1e2f3a4b5c6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# CArtei#251: deleting an Abfrage, reopening a damage (fixed_by -> NULL) and
# edits of buildings/WGs left no trace. Damages keep the photo bytes out of the
# snapshot. Triggers only, no data change: earlier edits stay unrecorded.
_TABLES = {
    'building': set(),
    'wg': set(),
    'ag_abfrage': set(),
    'room_damage': {'photo_data'},
    'wg_damage': {'photo_data'},
}


def upgrade() -> None:
    for table, exclude in _TABLES.items():
        op.execute(create_audit_trigger_sql(table, exclude=exclude))


def downgrade() -> None:
    for table in _TABLES:
        op.execute(drop_audit_trigger_sql(table))
