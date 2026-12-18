from collections.abc import Callable
from datetime import timedelta
from functools import lru_cache

import httpx
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.catalog import sample
from app.catalog.igdb import IgdbClient
from app.catalog.schemas import CatalogGame
from app.config import get_settings
from app.models import CatalogCache, now

SEARCH_TTL = timedelta(days=1)
GAME_TTL = timedelta(days=7)
MIN_QUERY_LENGTH = 2
MAX_QUERY_LENGTH = 100


class CatalogUnavailable(Exception):
    pass


def search(db: Session, query: str, limit: int = 8) -> list[CatalogGame]:
    query = " ".join(query.casefold().split())[:MAX_QUERY_LENGTH]
    if len(query) < MIN_QUERY_LENGTH:
        return []
    client = igdb_client()
    if not client:
        return sample.search(query, limit)
    return _cached(db, f"search:{limit}:{query}", SEARCH_TTL, lambda: client.search(query, limit))


def get(db: Session, igdb_id: int) -> CatalogGame | None:
    client = igdb_client()
    # Ids negativos são da lista de exemplo, mesmo com a IGDB já configurada.
    if not client or igdb_id < 0:
        return sample.get(igdb_id)
    games = _cached(db, f"game:{igdb_id}", GAME_TTL, lambda: client.get(igdb_id))
    return games[0] if games else None


@lru_cache
def igdb_client() -> IgdbClient | None:
    """Única instância, para reaproveitar conexões e token. None = usar a lista de exemplo."""
    settings = get_settings()
    if not settings.igdb_enabled:
        return None
    return IgdbClient(settings.igdb_client_id, settings.igdb_client_secret)


def _cached(
    db: Session, key: str, ttl: timedelta, fetch: Callable[[], list[CatalogGame]]
) -> list[CatalogGame]:
    entry = db.get(CatalogCache, key)
    if entry and entry.expires_at > now():
        return [CatalogGame.model_validate(game) for game in entry.payload]
    try:
        games = fetch()
    except (httpx.HTTPError, ValueError, KeyError) as error:
        raise CatalogUnavailable from error
    if games:
        _store(db, key, ttl, games)
    return games


def _store(db: Session, key: str, ttl: timedelta, games: list[CatalogGame]) -> None:
    payload = [game.model_dump() for game in games]
    try:
        with db.begin_nested():
            db.execute(delete(CatalogCache).where(CatalogCache.expires_at <= now()))
            db.merge(CatalogCache(key=key, payload=payload, expires_at=now() + ttl))
    except IntegrityError:
        pass  # Outra requisição gravou a mesma chave primeiro.
    # Encerra já a transação: o agente ainda vai esperar a IA depois de consultar o catálogo.
    db.commit()
