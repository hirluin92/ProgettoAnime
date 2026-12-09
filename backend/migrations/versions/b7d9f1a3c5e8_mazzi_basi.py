"""mazzi_basi: mazzi personali del Duello a basi e mazzo pronto ricevuto in regalo

Revision ID: b7d9f1a3c5e8
Revises: c4e6a8b0d2f4
Create Date: 2026-12-09 22:00:00
"""

import sqlalchemy as sa
from alembic import op

revision = "b7d9f1a3c5e8"
down_revision = "c4e6a8b0d2f4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("profiles", sa.Column("mazzi_basi", sa.JSON(), nullable=True))
    op.add_column("profiles", sa.Column("regalo_basi", sa.String(16), nullable=True))


def downgrade() -> None:
    op.drop_column("profiles", "regalo_basi")
    op.drop_column("profiles", "mazzi_basi")
