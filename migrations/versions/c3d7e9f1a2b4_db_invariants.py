"""DB-level invariants: tenancy dates, sublet source, uebergabe side, abfrage dates, room/wg

Revision ID: c3d7e9f1a2b4
Revises: b8e2f4a6c0d1
Create Date: 2026-12-02 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'c3d7e9f1a2b4'
down_revision: Union[str, Sequence[str], None] = 'b8e2f4a6c0d1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_CHECKS = (
    ('tenant_room_assignment_moved_order', 'tenant_room_assignment',
     'moved_out IS NULL OR moved_out >= moved_in'),
    ('tenant_room_assignment_key_order', 'tenant_room_assignment',
     'key_returned IS NULL OR key_received IS NULL OR key_returned >= key_received'),
    ('tenant_room_assignment_mailbox_key_order', 'tenant_room_assignment',
     'mailbox_key_returned IS NULL OR mailbox_key_received IS NULL '
     'OR mailbox_key_returned >= mailbox_key_received'),
    ('tenant_room_assignment_sublet_source', 'tenant_room_assignment',
     'sublet_of_tenant_id IS NULL OR (is_sublet AND sublet_of_tenant_id <> tenant_id)'),
    ('uebergabe_has_side', 'uebergabe',
     'outgoing_assignment_id IS NOT NULL OR incoming_assignment_id IS NOT NULL'),
    ('ag_abfrage_date_order', 'ag_abfrage',
     'date <= ends_at AND ends_at <= grace_ends_at'),
    ('room_size_nonnegative', 'room', 'size_sqm >= 0'),
)
_UNIQUES = (
    ('uq_room_wg_name', 'room', ['wg_id', 'name']),
    ('uq_wg_building_name', 'wg', ['building_id', 'name']),
)


def upgrade() -> None:
    """cartei_db#26. Prod was checked first: the only violation was a tenancy
    marked as sublet from its own tenant (a test row); that self-reference is
    meaningless and is cleared (audited via tenant_room_assignment's trigger).
    room.size_sqm = 0 is the seed placeholder for "not entered yet", hence >= 0.
    No overlap constraint per room (two-bed rooms, sublets) and none on
    tenant.soli_miete_wunsch (negative = paying into the Soli-Fonds)."""
    op.execute(
        "UPDATE tenant_room_assignment SET sublet_of_tenant_id = NULL "
        "WHERE sublet_of_tenant_id = tenant_id"
    )
    for name, table, condition in _CHECKS:
        op.create_check_constraint(name, table, condition)
    for name, table, cols in _UNIQUES:
        op.create_unique_constraint(name, table, cols)


def downgrade() -> None:
    for name, table, _ in reversed(_UNIQUES):
        op.drop_constraint(name, table, type_='unique')
    for name, table, _ in reversed(_CHECKS):
        op.drop_constraint(name, table, type_='check')
