"""vet consultations

Revision ID: 292f65ed4535
Revises: b65db1045454
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '292f65ed4535'
down_revision: Union[str, Sequence[str], None] = 'b65db1045454'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'vet_consultations',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('snake_id', sa.Uuid(), nullable=False),
        sa.Column('symptoms', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('recommendation', sa.Text(), nullable=False),
        sa.Column('severity', sa.String(length=24), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("severity IN ('observe','improve_conditions','see_vet')", name='ck_vet_severity'),
        sa.ForeignKeyConstraint(['snake_id'], ['snakes.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_vet_consultations_snake_created', 'vet_consultations', ['snake_id', 'created_at'])


def downgrade() -> None:
    op.drop_index('ix_vet_consultations_snake_created', table_name='vet_consultations')
    op.drop_table('vet_consultations')