import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.library.schemas import GameOut, GameUpdate
from app.models import ProposalKind, ProposalStatus


class UpdateGamePayload(BaseModel):
    game_id: uuid.UUID
    title: str
    cover_url: str | None
    changes: GameUpdate


class ProposalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: ProposalKind
    status: ProposalStatus
    payload: dict[str, Any]


class ConfirmIn(BaseModel):
    payload: dict[str, Any] | None = None


class ChatIn(BaseModel):
    content: str = Field(min_length=1, max_length=4000, pattern=r"\S")


class ChatMessageOut(BaseModel):
    id: uuid.UUID
    role: Literal["user", "assistant"]
    content: str
    proposals: list[ProposalOut]
    created_at: datetime


class PlayNextIn(BaseModel):
    minutes: int | None = Field(default=None, ge=1, le=1440)
    mood: str | None = Field(default=None, max_length=200)
    exclude_ids: list[uuid.UUID] = []


class GameRef(BaseModel):
    id: uuid.UUID
    title: str


class MemoryRef(BaseModel):
    id: uuid.UUID
    content: str


class BasedOn(BaseModel):
    games: list[GameRef]
    memories: list[MemoryRef]


class RecommendationOut(BaseModel):
    id: uuid.UUID
    game: GameOut
    reason: str
    source: Literal["ai", "rules"]
    based_on: BasedOn
    accepted: bool | None


class FeedbackIn(BaseModel):
    accepted: bool
