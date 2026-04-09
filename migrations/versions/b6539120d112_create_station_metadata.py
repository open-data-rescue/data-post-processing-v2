"""create odr_station_metadata

Revision ID: b6539120d112
Revises: 6b85f9c3707d
Create Date: 2026-03-10 11:49:53.265079

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'b6539120d112'
down_revision: Union[str, Sequence[str], None] = '6b85f9c3707d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    """Upgrade schema - create odr_station_metadata table."""
    op.create_table('odr_station_metadata',
        # ECCC db has the stationID as the PKey and it is an integer
        sa.Column('station_id', sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint('station_id'),
        sa.Column('station_name', sa.String(length=255), nullable=True),
        sa.Column('start_date', sa.Date(), nullable=True),
        sa.Column('end_date', sa.Date(), nullable=True),
        sa.Column('source_id', sa.String(length=100), nullable=True),
        sa.Column('WMOID', sa.String(length=50), nullable=True),
        sa.Column('MSCID', sa.String(length=50), nullable=True),
        sa.Column('other_station_name', sa.String(length=100), nullable=True),
        sa.Column('region', sa.String(length=100), nullable=True),
        sa.Column('latitude', sa.Numeric(precision=7,scale=3), nullable=True),
        sa.Column('document_latitude', sa.String(length=100), nullable=True),
        sa.Column('longitude', sa.Numeric(precision=7,scale=3), nullable=True),
        sa.Column('document_longitude', sa.String(length=100), nullable=True),
        sa.Column('elevation', sa.Numeric(precision=10,scale=3), nullable=True),
        sa.Column('document_elevation', sa.String(length=100), nullable=True),
        sa.Column('timezone', sa.String(length=100), nullable=False),
        sa.Column('UTC_offset', sa.Numeric(precision=6,scale=3), nullable=False),
        sa.Column('document_country', sa.String(length=255), nullable=True),
        sa.Column('additional_territory_designators', sa.Text(), nullable=True),
        sa.Column('observation_times_local', sa.String(255), nullable=True),
        sa.Column('originator_organization', sa.String(500), nullable=True),
        sa.Column('originator_name', sa.String(255), nullable=True),
        sa.Column('originator_position', sa.String(255), nullable=True),
        sa.Column('originator_address', sa.Text(), nullable=True),
        sa.Column('project', sa.String(100),
        sa.ForeignKey("odr_global_metadata.project")),
    )


def downgrade() -> None:
    """Downgrade schema - drop odr_station_metadata table."""
    op.drop_table('odr_station_metadata')
