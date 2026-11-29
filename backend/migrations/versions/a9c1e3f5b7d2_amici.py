"""amici: richieste di amicizia e inviti alle sfide a duello

Revision ID: a9c1e3f5b7d2
Revises: b8d0f2a4c6e1
Create Date: 2026-11-29 12:00:00
"""

import sqlalchemy as sa
from alembic import op

revision = "a9c1e3f5b7d2"
down_revision = "b8d0f2a4c6e1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "amicizie",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("da_id", sa.String(36), nullable=False),
        sa.Column("a_id", sa.String(36), nullable=False),
        sa.Column("stato", sa.String(10), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("da_id", "a_id", name="uq_amicizia"),
    )
    op.create_index("ix_amicizie_da_id", "amicizie", ["da_id"])
    op.create_index("ix_amicizie_a_id", "amicizie", ["a_id"])
    op.create_table(
        "inviti_sfida",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("da_id", sa.String(36), nullable=False),
        sa.Column("a_id", sa.String(36), nullable=False),
        sa.Column("codice", sa.String(12), nullable=False),
        sa.Column("chiuso", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_inviti_sfida_da_id", "inviti_sfida", ["da_id"])
    op.create_index("ix_inviti_sfida_a_id", "inviti_sfida", ["a_id"])


def downgrade() -> None:
    op.drop_index("ix_inviti_sfida_a_id", table_name="inviti_sfida")
    op.drop_index("ix_inviti_sfida_da_id", table_name="inviti_sfida")
    op.drop_table("inviti_sfida")
    op.drop_index("ix_amicizie_a_id", table_name="amicizie")
    op.drop_index("ix_amicizie_da_id", table_name="amicizie")
    op.drop_table("amicizie")
