"""create odr_global_metadata

Revision ID: 6b85f9c3707d
Revises: d7929bc5d967
Create Date: 2026-03-05 17:35:43.896276

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6b85f9c3707d'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('odr_global_metadata',
      # We put in a primary key so that we can user relationships etc
      sa.Column('pkey', sa.Integer(), nullable=False),
      sa.PrimaryKeyConstraint('pkey'),
      sa.Column('source', sa.String(length=100), nullable=True),
      sa.Column('project', sa.String(length=100), nullable=False),
      sa.UniqueConstraint('project', name='uq_meta_project'),
      sa.Column('country', sa.String(length=100), nullable=True),
      # ISO3 should only be 3 characters ...
      sa.Column('territoryOfOriginOfData_ISO3CountryCode', sa.String(length=6), nullable=True),
      # FIPS code is the US geographic identifier, which is a short (usually 2 char) string
      sa.Column('fipsCode', sa.String(length=6), nullable=True),
      sa.Column('continent', sa.String(length=100), nullable=True),
      sa.Column('regionOfOriginOfData', sa.String(length=100), nullable=True),
      # sa.Column('descriptionDataset', sa.String(length=100), nullable=True),
      # sa.Column('dataRepository', sa.String(length=100), nullable=True),
      sa.Column('stationDataPolicy', sa.String(length=100), nullable=True),
      # sa.Column('useConstraints', sa.String(length=100), nullable=True),
      # sa.Column('dataUpdateStatus', sa.String(length=100), nullable=True),
      sa.Column('version', sa.String(length=10), nullable=True),
      sa.Column('metadataStandard', sa.String(length=30), nullable=True),
      # sa.Column('stationMetadataLink', sa.String(length=100), nullable=True),
      sa.Column('applicationArea', sa.String(length=40), nullable=True),
      sa.Column('pointOfContact', sa.String(length=100), nullable=True),
      sa.Column('pointOfContactName', sa.String(length=100), nullable=True),
      sa.Column('pointOfContactPosition', sa.String(length=100), nullable=True),
      sa.Column('pointOfContactAddress', sa.String(length=100), nullable=True),
      sa.Column('prinicpalInvestigatorName', sa.String(length=100), nullable=True),
      sa.Column('principlaInvestigatorAddress', sa.String(length=100), nullable=True),
      # sa.Column('principalInvestigatorOnlineResource', sa.String(length=100), nullable=True),
      sa.Column('timestep', sa.String(length=30), nullable=True),
      sa.Column('observationFrequency', sa.String(length=50), nullable=True),
      sa.Column('spatialExtent', sa.String(length=20), nullable=True),
      # sa.Column('observedVariableMeasurandDomain', sa.String(length=100), nullable=True),
      # sa.Column('observedVariableMeasurandSubdomain', sa.String(length=100), nullable=True),
      sa.Column('representativenessOfObservation', sa.String(20), nullable=True),
      sa.Column('stationStatus', sa.String(length=15), nullable=True),
      # sa.Column('measurementObservingMethod', sa.String(length=100), nullable=True),
      # sa.Column('instrumentSpecifications', sa.String(length=100), nullable=True),
      # sa.Column('instrumentOperatingStatus', sa.String(length=100), nullable=True),
      # Datetime should be typed
      sa.Column('creationDate', sa.Date(), nullable=True),
      sa.Column('revisionDate', sa.Date(), nullable=True),
      # Language of the metadata composed of an ISO639-2/T three letter language code 
      # and an ISO3166-1 three letter country code?? i.e en for english
      sa.Column('languageCode', sa.String(length=7), nullable=True),
      # MD_CharacterSetCode
      sa.Column('characterEncoding', sa.String(length=15), nullable=True),
      # sa.Column('statusOfObservation', sa.String(length=100), nullable=True),
      sa.Column('qualityFlaggingSystem', sa.String(length=20), nullable=True),
      sa.Column('traceability', sa.String(length=20), nullable=True),
      # Is this the link to more metadata as per spec or something else?
      sa.Column('link', sa.String(length=255), nullable=True),
    )

def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('odr_global_metadata')
