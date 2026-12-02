"""CHECK constraints for internal_note categories and AG names

Revision ID: d5f1a3b7c9e2
Revises: c3d7e9f1a2b4
Create Date: 2026-12-02 14:30:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'd5f1a3b7c9e2'
down_revision: Union[str, Sequence[str], None] = 'c3d7e9f1a2b4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Frozen copies of the enum values / pattern as of this revision; a later enum
# change gets its own migration.
_AG_NAME = r"ag_name ~ '^(ag|gr|in)\.[a-z0-9][a-z0-9._-]*$'"
_CHECKS = (
    ('internal_note_source_group_valid', 'internal_note',
     "source_group IN ('mietverwaltung', 'clustersprechende', 'belegung')"),
    ('internal_note_subject_type_valid', 'internal_note',
     "subject_type IN ('tenant', 'cluster', 'wg', 'room_assignment')"),
    ('ag_abfrage_result_ag_name_format', 'ag_abfrage_result', _AG_NAME),
    ('ag_abfrage_health_ag_name_format', 'ag_abfrage_health', _AG_NAME),
)


def upgrade() -> None:
    """cartei_db#29. Prod was checked first: all values fit (incl. 'belegung' /
    'room_assignment', which CArtei writes but the cartei_db enums lacked until
    now). internal_note.subject_id stays a polymorphic id without FK."""
    for name, table, condition in _CHECKS:
        op.create_check_constraint(name, table, condition)


def downgrade() -> None:
    for name, table, _ in reversed(_CHECKS):
        op.drop_constraint(name, table, type_='check')
