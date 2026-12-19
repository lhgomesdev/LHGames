import logging
from collections.abc import Iterable
from datetime import timedelta
from functools import lru_cache

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.achievements import service as achievements
from app.catalog import service as catalog
from app.catalog.schemas import CatalogGame
from app.config import get_settings
from app.library import service as library
from app.models import Game, GameStatus, SteamSync, now
from app.steam.client import OwnedGame, SteamAccessDenied, SteamClient, SteamUnavailable
from app.steam.schemas import (
    LibraryGame,
    SteamGame,
    SteamImportItem,
    SteamImportResult,
    SteamSyncResult,
)

logger = logging.getLogger(__name__)

PC = "PC (Microsoft Windows)"
PC_NAMES = {PC.casefold(), "pc", "windows", "steam", "pc (steam)", "steam (pc)", "steam deck"}
RECENT = timedelta(days=14)
SYNC_INTERVAL = timedelta(hours=6)
# A Steam não diz se o jogo foi zerado. Só arriscamos bem acima da duração normal; na
# dúvida fica como pausado, que o usuário corrige antes de importar.
FINISHED_FACTOR = 1.5


class SteamNotConfigured(Exception):
    pass


class LibraryChanged(Exception):
    """Outra gravação incluiu um dos jogos durante a importação."""


class LibraryIndex:
    """Acha o jogo da biblioteca que corresponde a um da Steam."""

    def __init__(self, games: Iterable[Game]) -> None:
        self._by_steam_id: dict[int, Game] = {}
        self._by_igdb_id: dict[int, Game] = {}
        for game in games:
            self.add(game)

    def add(self, game: Game) -> None:
        if game.steam_app_id is not None:
            self._by_steam_id[game.steam_app_id] = game
        if game.igdb_id is not None and game.platform.strip().casefold() in PC_NAMES:
            self._by_igdb_id.setdefault(game.igdb_id, game)

    def has_steam_id(self, app_id: int) -> bool:
        return app_id in self._by_steam_id

    def find(self, app_id: int, match: CatalogGame | None) -> Game | None:
        linked = self._by_steam_id.get(app_id)
        return linked or (self._by_igdb_id.get(match.igdb_id) if match else None)


@lru_cache
def steam_client() -> SteamClient | None:
    """Única instância, para a importação reaproveitar a lista que a tela acabou de pedir."""
    settings = get_settings()
    if not settings.steam_enabled:
        return None
    return SteamClient(settings.steam_api_key, settings.steam_id)


def list_games(db: Session) -> list[SteamGame]:
    owned = _client().owned_games()
    try:
        matches = catalog.get_by_steam_ids(db, [game.app_id for game in owned])
    except catalog.CatalogUnavailable:
        matches = {}
    index = LibraryIndex(library.list_games(db))
    games = [_to_steam_game(game, matches.get(game.app_id), index) for game in owned]
    # Sem correspondência costuma ser programa ou ferramenta: vai para o fim.
    return sorted(games, key=lambda game: (game.igdb_id is None, -game.hours_played, game.title))


def import_games(db: Session, items: list[SteamImportItem]) -> SteamImportResult:
    client = _client()
    statuses = {item.steam_app_id: item.status for item in items}
    owned = client.owned_games(reuse_recent=True)
    # Do mais jogado para o menos: se dois forem o mesmo jogo na IGDB (demo, edição
    # antiga), vale o status e o vínculo do primeiro.
    chosen = sorted(
        (game for game in owned if game.app_id in statuses),
        key=lambda game: -game.minutes_played,
    )
    index = LibraryIndex(library.list_games(db))
    # Se a IGDB falhar aqui, a importação para: seguir criaria jogos sem ficha ou repetidos.
    matches = catalog.get_by_steam_ids(
        db, [game.app_id for game in chosen if not index.has_steam_id(game.app_id)]
    )

    added: list[Game] = []
    updated: set[Game] = set()
    for owned_game in chosen:
        match = matches.get(owned_game.app_id)
        game = index.find(owned_game.app_id, match)
        if game:
            _sync(game, owned_game)
            updated.add(game)
        else:
            game = _new_game(owned_game, match, statuses[owned_game.app_id])
            index.add(game)
            added.append(game)

    db.add_all(added)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise LibraryChanged from error

    if not _refresh_achievements(db, client):
        # Sem o registro, a próxima sincronização não espera o intervalo para tentar de novo.
        db.execute(delete(SteamSync))
    db.commit()
    return SteamImportResult(added=len(added), updated=len(updated.difference(added)))


def sync(db: Session) -> SteamSyncResult:
    client = _client()
    last_sync = db.scalar(select(SteamSync.synced_at))
    if last_sync and now() - last_sync < SYNC_INTERVAL:
        return SteamSyncResult(synced=False, updated=0, synced_at=last_sync)

    owned = client.owned_games()
    # As conquistas vêm antes para as horas não travarem linhas enquanto a Steam responde.
    complete = _refresh_achievements(db, client)
    updated = _raise_hours(db, owned)
    synced_at = now()
    if complete:
        db.merge(SteamSync(id=1, synced_at=synced_at))
    try:
        db.commit()
    except IntegrityError:
        # Duas abas na primeira sincronização: a outra já gravou estes mesmos dados.
        db.rollback()
        updated = 0
    return SteamSyncResult(synced=True, updated=updated, synced_at=synced_at)


def suggest_status(game: OwnedGame, hours_to_beat: float | None) -> GameStatus:
    if not game.minutes_played:
        return GameStatus.BACKLOG
    if game.minutes_last_two_weeks or (
        game.last_played_at and game.last_played_at > now() - RECENT
    ):
        return GameStatus.PLAYING
    if hours_to_beat and game.hours_played >= hours_to_beat * FINISHED_FACTOR:
        return GameStatus.FINISHED
    return GameStatus.PAUSED


def _client() -> SteamClient:
    client = steam_client()
    if not client:
        raise SteamNotConfigured
    return client


def _refresh_achievements(db: Session, client: SteamClient) -> bool:
    """Uma falha aqui desfaz só as conquistas. Devolve se deu certo."""
    try:
        with db.begin_nested():
            achievements.refresh_counts(db, client)
    except (SteamUnavailable, SteamAccessDenied) as error:
        logger.warning("Conquistas não atualizadas: %s", type(error).__name__)
        return False
    return True


def _raise_hours(db: Session, owned: list[OwnedGame]) -> int:
    """Aumenta as horas dos jogos vinculados. Devolve quantos mudaram."""
    hours = {game.app_id: game.hours_played for game in owned}
    # populate_existing: o usuário pode ter editado as horas durante as chamadas à Steam.
    linked = db.scalars(
        select(Game).where(Game.steam_app_id.is_not(None)),
        execution_options={"populate_existing": True},
    )
    behind = [game for game in linked if hours.get(game.steam_app_id, 0) > game.hours_played]
    for game in behind:
        game.hours_played = hours[game.steam_app_id]
    return len(behind)


def _to_steam_game(game: OwnedGame, match: CatalogGame | None, index: LibraryIndex) -> SteamGame:
    in_library = index.find(game.app_id, match)
    hours_to_beat = match.hours_to_beat if match else None
    return SteamGame(
        steam_app_id=game.app_id,
        title=match.title if match else game.title,
        cover_url=(match and match.cover_url) or game.cover_url,
        hours_played=game.hours_played,
        last_played_at=game.last_played_at,
        igdb_id=match.igdb_id if match else None,
        hours_to_beat=hours_to_beat,
        suggested_status=suggest_status(game, hours_to_beat),
        library_game=LibraryGame.model_validate(in_library) if in_library else None,
    )


def _sync(game: Game, owned: OwnedGame) -> None:
    if game.steam_app_id is None:
        game.steam_app_id = owned.app_id
    game.hours_played = max(game.hours_played, owned.hours_played)


def _new_game(owned: OwnedGame, match: CatalogGame | None, status: GameStatus) -> Game:
    details = match.model_dump(exclude={"platforms"}) if match else {"title": owned.title}
    return Game(
        **details
        | {
            "cover_url": details.get("cover_url") or owned.cover_url,
            "steam_app_id": owned.app_id,
            "platform": PC,
            "status": status,
            "hours_played": owned.hours_played,
            # A última sessão é a melhor pista de quando o jogo foi zerado.
            "finished_at": owned.last_played_at if status == GameStatus.FINISHED else None,
        }
    )
