"""Classificata sul Duello a basi: punti e classifica ripartono da zero (milestone 80)

Revision ID: c8e0a2b4d6f8
Revises: b7d9f1a3c5e8
Create Date: 2026-12-09
"""

import sqlalchemy as sa
from alembic import op

revision = "c8e0a2b4d6f8"
down_revision = "b7d9f1a3c5e8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # decisione dell'utente del 2026-12-09: la Classificata a basi è un gioco nuovo, si riparte
    # tutti da 1000 punti; i fantasmi vecchi (mazzi da duello da 8 carte) non servono più
    op.execute(sa.text("UPDATE profiles SET mmr = 1000, ranked_partite = 0"))
    op.execute(sa.text("DELETE FROM ranked_ghosts"))


def downgrade() -> None:
    # i punti di prima non si possono ricostruire
    pass
