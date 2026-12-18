from collections.abc import Callable
from datetime import timedelta
from functools import lru_cache

import httpx
from sqlalchemy import delete, select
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


def get_by_steam_ids(db: Session, steam_ids: list[int]) -> dict[int, CatalogGame]:
    """Jogos da IGDB por id da Steam. Ids que ela não conhece ficam de fora."""
    client = igdb_client()
    if not client or not steam_ids:
        return {}
    keys = {f"steam:{steam_id}": steam_id for steam_id in steam_ids}
    cached = db.scalars(
        select(CatalogCache).where(CatalogCache.key.in_(keys), CatalogCache.expires_at > now())
    )
    found = {keys[entry.key]: CatalogGame.model_validate(entry.payload[0]) for entry in cached}
    missing = [steam_id for steam_id in keys.values() if steam_id not in found]
    if missing:
        fetched = _fetch(lambda: client.get_by_steam_ids(missing))
        _store(db, GAME_TTL, {f"steam:{steam_id}": [game] for steam_id, game in fetched.items()})
        found |= fetched
    return found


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
    games = _fetch(fetch)
    if games:
        _store(db, ttl, {key: games})
    return games


def _fetch[T](fetch: Callable[[], T]) -> T:
    try:
        return fetch()
    except (httpx.HTTPError, ValueError, KeyError) as error:
        raise CatalogUnavailable from error


def _store(db: Session, ttl: timedelta, entries: dict[str, list[CatalogGame]]) -> None:
    expires_at = now() + ttl
    try:
        with db.begin_nested():
            db.execute(delete(CatalogCache).where(CatalogCache.expires_at <= now()))
            db.add_all(
                CatalogCache(
                    key=key,
                    payload=[game.model_dump() for game in games],
                    expires_at=expires_at,
                )
                for key, games in entries.items()
            )
    except IntegrityError:
        pass  # Outra requisição gravou a mesma chave primeiro.
    # Encerra já a transação: o agente ainda vai esperar a IA depois de consultar o catálogo.
    db.commit()
