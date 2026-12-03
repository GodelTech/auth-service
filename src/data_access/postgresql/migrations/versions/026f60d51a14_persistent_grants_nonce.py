"""persistent_grants_nonce

Revision ID: 026f60d51a14
Revises: a9b3da91b421
Create Date: 2026-12-03 15:10:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '026f60d51a14'
down_revision = 'a9b3da91b421'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        'persistent_grants', sa.Column('nonce', sa.String(), nullable=True)
    )


def downgrade() -> None:
    op.drop_column('persistent_grants', 'nonce')
