"""deposit calculator: damage_cost, deposit_settlement, and assignment.deposit_amount

Revision ID: c8d9e0f1a2b3
Revises: a1d9c4e7b2f3
Create Date: 2026-11-29 13:00:00.000000

"""
from decimal import Decimal
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from cartei_db.base import create_audit_trigger_sql, drop_audit_trigger_sql


# revision identifiers, used by Alembic.
revision: str = 'c8d9e0f1a2b3'
down_revision: Union[str, Sequence[str], None] = 'a1d9c4e7b2f3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_SIZED_LINES = (
    'BODEN_FLECKEN',
    'BODEN_LOECHER',
    'FUSSLEISTE_FLECKEN',
    'WAND_FLECKEN',
    'WAND_LOECHER',
    'WAND_KLEBER',
    'TUER_FLECKEN',
    'TUER_LOECHER',
    'FENSTER_RAHMEN_FLECKEN',
    'FENSTER_BANK_FLECKEN',
    'FENSTER_KLEBER',
    'BETT_FLECKEN',
    'BETT_LOECHER',
    'MATRATZE_FLECKEN',
    'SCHREIBTISCH_FLECKEN',
    'SCHREIBTISCH_LOECHER',
    'SCHRANK_FLECKEN',
    'SCHRANK_LOECHER',
)

_SIZE_DEFAULTS = (
    ('LT1', Decimal('10.00')),
    ('MID', Decimal('25.00')),
    ('GT', Decimal('50.00')),
)

_VALID_LINES_SQL = (
    "'BODEN_FLECKEN', 'BODEN_LOECHER', 'FUSSLEISTE_FLECKEN', "
    "'WAND_FLECKEN', 'WAND_LOECHER', 'WAND_KLEBER', "
    "'TUER_FLECKEN', 'TUER_LOECHER', "
    "'FENSTER_RAHMEN_FLECKEN', 'FENSTER_BANK_FLECKEN', 'FENSTER_KLEBER', "
    "'BETT_FLECKEN', 'BETT_LOECHER', 'MATRATZE_FLECKEN', "
    "'SCHREIBTISCH_FLECKEN', 'SCHREIBTISCH_LOECHER', "
    "'SCHRANK_FLECKEN', 'SCHRANK_LOECHER', 'SONSTIGES', "
    "'KEY_ROOM', 'KEY_MAILBOX'"
)


def upgrade() -> None:
    op.add_column(
        'tenant_room_assignment',
        sa.Column('deposit_amount', sa.Numeric(precision=10, scale=2), nullable=True),
    )
    op.create_check_constraint(
        'ck_assignment_deposit_nonneg',
        'tenant_room_assignment',
        'deposit_amount IS NULL OR deposit_amount >= 0',
    )

    op.create_table(
        'damage_cost',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('line', sa.Text(), nullable=False),
        sa.Column('size', sa.Text(), nullable=True),
        sa.Column('base_cost', sa.Numeric(precision=10, scale=2), server_default='0', nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'line', 'size',
            name='uq_damage_cost_line_size',
            postgresql_nulls_not_distinct=True,
        ),
        sa.CheckConstraint('base_cost >= 0', name='ck_damage_cost_nonneg'),
        sa.CheckConstraint(f'line IN ({_VALID_LINES_SQL})', name='ck_damage_cost_line'),
        sa.CheckConstraint("size IS NULL OR size IN ('LT1', 'MID', 'GT')", name='ck_damage_cost_size'),
    )
    op.execute(create_audit_trigger_sql('damage_cost'))

    op.create_table(
        'deposit_settlement',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('assignment_id', sa.Integer(), nullable=False),
        sa.Column('override_deduction', sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column(
            'item_overrides',
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column('note', sa.Text(), nullable=True),
        sa.Column('settled_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('settled_by_id', sa.Integer(), nullable=True),
        sa.Column('deposit_amount', sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column('calculated_deduction', sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column('settled_items', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(['assignment_id'], ['tenant_room_assignment.id']),
        sa.ForeignKeyConstraint(['settled_by_id'], ['tenant.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('assignment_id'),
        sa.CheckConstraint('deposit_amount IS NULL OR deposit_amount >= 0', name='ck_deposit_settlement_deposit_nonneg'),
        sa.CheckConstraint('calculated_deduction IS NULL OR calculated_deduction >= 0', name='ck_deposit_settlement_calc_nonneg'),
        sa.CheckConstraint('override_deduction IS NULL OR override_deduction >= 0', name='ck_deposit_settlement_override_nonneg'),
        sa.CheckConstraint(
            'override_deduction IS NULL OR deposit_amount IS NULL OR override_deduction <= deposit_amount',
            name='ck_deposit_settlement_override_cap',
        ),
        sa.CheckConstraint('(settled_at IS NULL) = (settled_by_id IS NULL)', name='ck_deposit_settlement_settled_pair'),
        sa.CheckConstraint(
            '(settled_at IS NULL) = (deposit_amount IS NULL) AND (settled_at IS NULL) = (calculated_deduction IS NULL)',
            name='ck_deposit_settlement_settled_snapshot',
        ),
    )
    op.execute(create_audit_trigger_sql('deposit_settlement'))

    damage_cost_table = sa.table(
        'damage_cost',
        sa.column('line', sa.Text),
        sa.column('size', sa.Text),
        sa.column('base_cost', sa.Numeric(10, 2)),
    )
    rows = [
        {'line': line, 'size': size, 'base_cost': cost}
        for line in _SIZED_LINES
        for size, cost in _SIZE_DEFAULTS
    ]
    rows.append({'line': 'SONSTIGES', 'size': None, 'base_cost': Decimal('0.00')})
    rows.append({'line': 'KEY_ROOM', 'size': None, 'base_cost': Decimal('30.00')})
    rows.append({'line': 'KEY_MAILBOX', 'size': None, 'base_cost': Decimal('15.00')})
    op.bulk_insert(damage_cost_table, rows)


def downgrade() -> None:
    op.execute(drop_audit_trigger_sql('deposit_settlement'))
    op.drop_table('deposit_settlement')
    op.execute(drop_audit_trigger_sql('damage_cost'))
    op.drop_table('damage_cost')
    op.drop_constraint('ck_assignment_deposit_nonneg', 'tenant_room_assignment', type_='check')
    op.drop_column('tenant_room_assignment', 'deposit_amount')
