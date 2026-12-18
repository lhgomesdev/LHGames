import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import GameStatus


class GameCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    platform: str = Field(min_length=1, max_length=80)
    status: GameStatus = GameStatus.BACKLOG
    igdb_id: int | None = None
    cover_url: str | None = None
    backdrop_url: str | None = None
    summary: str | None = None
    genres: list[str] = []
    release_year: int | None = None
    hours_to_beat: float | None = Field(default=None, ge=0)
    hours_played: float = Field(default=0, ge=0)
    rating: int | None = Field(default=None, ge=1, le=10)
    notes: str = ""


class GameUpdate(BaseModel):
    """Campos ausentes não mudam. Só `rating` aceita null, para limpar a nota."""

    model_config = ConfigDict(extra="forbid")

    platform: str | None = Field(default=None, min_length=1, max_length=80)
    status: GameStatus | None = None
    hours_played: float | None = Field(default=None, ge=0)
    rating: int | None = Field(default=None, ge=1, le=10)
    notes: str | None = None

    @field_validator("platform", "status", "hours_played", "notes")
    @classmethod
    def not_null(cls, value):
        if value is None:
            raise ValueError("não pode ser nulo")
        return value


class AchievementCount(BaseModel):
    unlocked: int
    total: int


class GameOut(GameCreate):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    started_at: datetime | None
    finished_at: datetime | None
    achievements: AchievementCount | None
    created_at: datetime
    updated_at: datetime


class LibraryStats(BaseModel):
    total: int
    by_status: dict[GameStatus, int]
    hours_played: float
    backlog_hours: float
    average_rating: float | None
