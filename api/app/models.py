import uuid
from datetime import UTC, date, datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import JSON, ForeignKey, String, Text, UniqueConstraint, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, UtcDateTime

Json = JSON(none_as_null=True).with_variant(JSONB(none_as_null=True), "postgresql")


def now() -> datetime:
    return datetime.now(UTC)


class GameStatus(StrEnum):
    WISHLIST = "wishlist"
    BACKLOG = "backlog"
    PLAYING = "playing"
    PAUSED = "paused"
    FINISHED = "finished"
    DROPPED = "dropped"
    ENDLESS = "endless"  # online ou para jogar com amigos: não se zera


class ProposalKind(StrEnum):
    ADD_GAME = "add_game"
    UPDATE_GAME = "update_game"
    ADD_PURCHASE = "add_purchase"
    SAVE_MEMORY = "save_memory"


class ProposalStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    DISMISSED = "dismissed"


class PurchaseKind(StrEnum):
    GAME = "game"
    DLC = "dlc"
    MICROTRANSACTION = "microtransaction"
    SUBSCRIPTION = "subscription"
    OTHER = "other"


class Game(Base):
    __tablename__ = "games"
    __table_args__ = (
        UniqueConstraint("igdb_id", "platform", name="uq_games_igdb_platform"),
        UniqueConstraint("steam_app_id", name="uq_games_steam_app_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    igdb_id: Mapped[int | None]
    # Preenchido só pela importação da Steam, para sincronizar as horas depois.
    steam_app_id: Mapped[int | None]
    title: Mapped[str] = mapped_column(String(300), index=True)
    cover_url: Mapped[str | None] = mapped_column(Text)
    backdrop_url: Mapped[str | None] = mapped_column(Text)
    summary: Mapped[str | None] = mapped_column(Text)
    genres: Mapped[list[str]] = mapped_column(Json, default=list)
    release_year: Mapped[int | None]
    hours_to_beat: Mapped[float | None]
    platform: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(20), default=GameStatus.BACKLOG, index=True)
    hours_played: Mapped[float] = mapped_column(default=0)
    rating: Mapped[int | None]
    # Vêm da Steam. Nulos quando o jogo não tem conquistas ou não está vinculado.
    achievements_unlocked: Mapped[int | None]
    achievements_total: Mapped[int | None]
    notes: Mapped[str] = mapped_column(Text, default="")
    started_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    finished_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now, onupdate=now)

    @property
    def achievements(self) -> dict[str, int] | None:
        if not self.achievements_total:
            return None
        return {"unlocked": self.achievements_unlocked or 0, "total": self.achievements_total}


class SteamSync(Base):
    """Linha única (id 1) com a última sincronização que deu certo."""

    __tablename__ = "steam_sync"

    id: Mapped[int] = mapped_column(primary_key=True, default=1)
    synced_at: Mapped[datetime] = mapped_column(UtcDateTime)


class Purchase(Base):
    """Um gasto, em centavos de real. Zero é de graça; jogo sem compra é valor não informado."""

    __tablename__ = "purchases"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    game_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("games.id", ondelete="SET NULL"), index=True
    )
    # Cópia do nome: o gasto continua legível depois que o jogo sai da biblioteca.
    title: Mapped[str] = mapped_column(String(300))
    kind: Mapped[str] = mapped_column(String(20), default=PurchaseKind.GAME)
    amount_cents: Mapped[int]
    platform: Mapped[str | None] = mapped_column(String(80))
    store: Mapped[str | None] = mapped_column(String(80))
    purchased_on: Mapped[date | None]
    note: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now, onupdate=now)


class SpendingLimit(Base):
    """Linha única (id 1) com o limite mensal. Sem linha, não há limite."""

    __tablename__ = "spending_limit"

    id: Mapped[int] = mapped_column(primary_key=True, default=1)
    monthly_cents: Mapped[int]


class CatalogCache(Base):
    __tablename__ = "catalog_cache"

    key: Mapped[str] = mapped_column(String(300), primary_key=True)
    payload: Mapped[Any] = mapped_column(Json)
    expires_at: Mapped[datetime] = mapped_column(UtcDateTime)


class Memory(Base):
    __tablename__ = "memories"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    content: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(20), default="manual")
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now, onupdate=now)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    role: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text)
    # Só nas respostas da IA: passos e ferramentas usadas, para o modo dev.
    trace: Mapped[dict[str, Any] | None] = mapped_column(Json)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now, index=True)


class Proposal(Base):
    """Escrita sugerida pela IA. Só vira dado real quando o usuário confirma."""

    __tablename__ = "proposals"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    message_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("chat_messages.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(String(20))
    payload: Mapped[dict[str, Any]] = mapped_column(Json)
    status: Mapped[str] = mapped_column(String(20), default=ProposalStatus.PENDING)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now)
    resolved_at: Mapped[datetime | None] = mapped_column(UtcDateTime)


class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    game_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("games.id", ondelete="CASCADE"))
    minutes: Mapped[int | None]
    mood: Mapped[str | None] = mapped_column(String(200))
    reason: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(10))
    based_on: Mapped[dict[str, list[str]]] = mapped_column(Json, default=dict)
    accepted: Mapped[bool | None]
    # Candidatos, pontuação e resposta da IA, para o modo dev.
    trace: Mapped[dict[str, Any] | None] = mapped_column(Json)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now, index=True)
