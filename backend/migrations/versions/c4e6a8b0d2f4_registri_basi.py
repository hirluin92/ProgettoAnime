"""registri_basi: registro delle partite del Duello a basi (seme, mazzi, piani)

Revision ID: c4e6a8b0d2f4
Revises: a9c1e3f5b7d2
Create Date: 2026-12-08 18:00:00
"""

import sqlalchemy as sa
from alembic import op

revision = "c4e6a8b0d2f4"
down_revision = "a9c1e3f5b7d2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "registri_basi",
        sa.Column("codice", sa.String(8), primary_key=True),
        sa.Column("tipo", sa.String(8), nullable=False),
        sa.Column("dati", sa.JSON(), nullable=False),
        sa.Column("turni", sa.Integer(), nullable=False),
        sa.Column("finita", sa.Boolean(), nullable=False),
        sa.Column("segnalato", sa.Boolean(), nullable=False),
        sa.Column("nota", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_registri_basi_segnalato", "registri_basi", ["segnalato"])
    op.create_index("ix_registri_basi_updated_at", "registri_basi", ["updated_at"])


def downgrade() -> None:
    op.drop_index("ix_registri_basi_updated_at", "registri_basi")
    op.drop_index("ix_registri_basi_segnalato", "registri_basi")
    op.drop_table("registri_basi")
