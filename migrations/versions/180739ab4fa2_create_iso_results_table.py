"""Create ISO results table

Revision ID: 180739ab4fa2
Revises: b6539120d112
Create Date: 2026-04-08 14:44:26.751703

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = '180739ab4fa2'
down_revision: Union[str, Sequence[str], None] = 'b6539120d112'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    """Upgrade schema.""" 
    op.create_table('odr_iso_data',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.Column('station_id', sa.Integer(), nullable=False),
        sa.Column('station_name', sa.String(length=255), nullable=True),
        sa.Column('timezone', sa.String(length=100), nullable=False),
        sa.Column('UTC_offset', sa.Numeric(precision=6,scale=3), nullable=False),
        sa.Column('observation_datetime', sa.DateTime(), nullable=False),
        sa.Column('utc_datetime', sa.DateTime(), nullable=False),
        sa.Column('original_value', sa.Text(), nullable=True),
        sa.Column('unit', sa.String(length=255), nullable=True),
        sa.Column('value', sa.Numeric(precision=15,scale=5), nullable=True),
        sa.Column('iso_unit', sa.String(length=255), nullable=True),
        sa.Column('field_key', sa.String(length=255), nullable=False),
        sa.Column('field_id', sa.Integer(), nullable=False),
        sa.Column('annotation_id', sa.Integer(), nullable=False),
        sa.Column('transcription_id', sa.Integer(), nullable=False),
        sa.Column('page_id', sa.Integer(), nullable=False),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('odr_iso_data')
