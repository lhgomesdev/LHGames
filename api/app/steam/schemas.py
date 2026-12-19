import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models import GameStatus


class LibraryGame(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: GameStatus
    hours_played: float


class SteamGame(BaseModel):
    steam_app_id: int
    title: str
    cover_url: str | None
    hours_played: float
    last_played_at: datetime | None
    igdb_id: int | None
    hours_to_beat: float | None
    suggested_status: GameStatus
    library_game: LibraryGame | None


class SteamImportItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    steam_app_id: int
    status: GameStatus


class SteamImport(BaseModel):
    games: list[SteamImportItem]


class SteamImportResult(BaseModel):
    added: int
    updated: int


class SteamSyncResult(BaseModel):
    synced: bool
    updated: int
    synced_at: datetime
