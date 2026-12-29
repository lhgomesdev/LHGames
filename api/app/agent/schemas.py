import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.library.schemas import GameCreate, GameOut, GameUpdate
from app.models import ProposalKind, ProposalStatus
from app.spending.schemas import PurchaseDetails


class AddGamePayload(GameCreate):
    # Vazio quando o usuário não disse quanto pagou, e nas propostas antigas.
    purchases: list[PurchaseDetails] = []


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


class ToolTrace(BaseModel):
    name: str
    arguments: str
    result: str
    ok: bool
    duration_ms: int


class StepTrace(BaseModel):
    """Uma chamada ao modelo e as ferramentas que ele pediu nela."""

    duration_ms: int
    input_tokens: int
    output_tokens: int
    tools: list[ToolTrace] = []
    # A IA prometeu cartões sem criar nenhum, e a API pediu para corrigir.
    corrected: bool = False


class ChatTrace(BaseModel):
    model: str
    duration_ms: int
    steps: list[StepTrace]


class ChatMessageOut(BaseModel):
    id: uuid.UUID
    role: Literal["user", "assistant"]
    content: str
    proposals: list[ProposalOut]
    trace: ChatTrace | None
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


class FactorTrace(BaseModel):
    kind: str
    label: str
    points: float


class CandidateTrace(BaseModel):
    game_id: uuid.UUID
    title: str
    score: float
    chosen: bool
    factors: list[FactorTrace]


Fallback = Literal["not_configured", "unavailable", "invalid_reply"]


class RecommendationTrace(BaseModel):
    """Como a sugestão foi escolhida. Os candidatos vêm da maior para a menor pontuação."""

    model: str | None
    duration_ms: int
    input_tokens: int
    output_tokens: int
    fallback: Fallback | None
    reply: str | None
    candidates: list[CandidateTrace]


class RecommendationOut(BaseModel):
    id: uuid.UUID
    game: GameOut
    reason: str
    source: Literal["ai", "rules"]
    based_on: BasedOn
    accepted: bool | None
    trace: RecommendationTrace | None


class FeedbackIn(BaseModel):
    accepted: bool
