"""Contagem de conquistas e registro da última sincronização com a Steam"""

import sqlalchemy as sa

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("games", sa.Column("achievements_unlocked", sa.Integer()))
    op.add_column("games", sa.Column("achievements_total", sa.Integer()))
    op.create_table(
        "steam_sync",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=False),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TABLE steam_sync ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_table("steam_sync")
    op.drop_column("games", "achievements_total")
    op.drop_column("games", "achievements_unlocked")
