"""Vínculo com a Steam e registro de como cada recomendação foi escolhida"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("games") as games:
        games.add_column(sa.Column("steam_app_id", sa.Integer()))
        games.create_unique_constraint("uq_games_steam_app_id", ["steam_app_id"])
    op.add_column(
        "recommendations",
        sa.Column("trace", sa.JSON().with_variant(postgresql.JSONB(), "postgresql")),
    )


def downgrade() -> None:
    op.drop_column("recommendations", "trace")
    with op.batch_alter_table("games") as games:
        games.drop_constraint("uq_games_steam_app_id", type_="unique")
        games.drop_column("steam_app_id")
