from pydantic import BaseModel


class CatalogGame(BaseModel):
    igdb_id: int
    title: str
    cover_url: str | None = None
    backdrop_url: str | None = None
    summary: str | None = None
    genres: list[str] = []
    platforms: list[str] = []
    release_year: int | None = None
    hours_to_beat: float | None = None
