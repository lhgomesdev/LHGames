"""Tabelas iniciais"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TABLES = ("games", "catalog_cache", "memories", "chat_messages", "proposals", "recommendations")

Json = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
Timestamp = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "games",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("igdb_id", sa.Integer()),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("cover_url", sa.Text()),
        sa.Column("backdrop_url", sa.Text()),
        sa.Column("summary", sa.Text()),
        sa.Column("genres", Json, nullable=False),
        sa.Column("release_year", sa.Integer()),
        sa.Column("hours_to_beat", sa.Double()),
        sa.Column("platform", sa.String(80), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("hours_played", sa.Double(), nullable=False),
        sa.Column("rating", sa.Integer()),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("started_at", Timestamp),
        sa.Column("finished_at", Timestamp),
        sa.Column("created_at", Timestamp, nullable=False),
        sa.Column("updated_at", Timestamp, nullable=False),
        sa.UniqueConstraint("igdb_id", "platform", name="uq_games_igdb_platform"),
    )
    op.create_index("ix_games_title", "games", ["title"])
    op.create_index("ix_games_status", "games", ["status"])

    op.create_table(
        "catalog_cache",
        sa.Column("key", sa.String(300), primary_key=True),
        sa.Column("payload", Json, nullable=False),
        sa.Column("expires_at", Timestamp, nullable=False),
    )

    op.create_table(
        "memories",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("source", sa.String(20), nullable=False),
        sa.Column("created_at", Timestamp, nullable=False),
        sa.Column("updated_at", Timestamp, nullable=False),
    )

    op.create_table(
        "chat_messages",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", Timestamp, nullable=False),
    )
    op.create_index("ix_chat_messages_created_at", "chat_messages", ["created_at"])

    op.create_table(
        "proposals",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "message_id",
            sa.Uuid(),
            sa.ForeignKey("chat_messages.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("payload", Json, nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", Timestamp, nullable=False),
        sa.Column("resolved_at", Timestamp),
    )
    op.create_index("ix_proposals_message_id", "proposals", ["message_id"])

    op.create_table(
        "recommendations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "game_id", sa.Uuid(), sa.ForeignKey("games.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("minutes", sa.Integer()),
        sa.Column("mood", sa.String(200)),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("source", sa.String(10), nullable=False),
        sa.Column("based_on", Json, nullable=False),
        sa.Column("accepted", sa.Boolean()),
        sa.Column("created_at", Timestamp, nullable=False),
    )
    op.create_index("ix_recommendations_created_at", "recommendations", ["created_at"])

    # O Supabase publica o schema `public` em uma API REST. RLS sem nenhuma policy
    # bloqueia esse acesso; a API não é afetada porque conecta como dona das tabelas.
    if op.get_context().dialect.name == "postgresql":
        for table in (*TABLES, "alembic_version"):
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    for table in reversed(TABLES):
        op.drop_table(table)
