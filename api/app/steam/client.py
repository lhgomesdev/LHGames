"""Cliente da Steam Web API (https://partner.steamgames.com/doc/webapi/IPlayerService)."""

import logging
import time
from collections.abc import Iterable
from datetime import UTC, datetime
from itertools import batched
from typing import Any, NamedTuple

import httpx

API_HOST = "api.steampowered.com"
SERVICE_URL = f"https://{API_HOST}/IPlayerService"
OWNED_GAMES_URL = f"{SERVICE_URL}/GetOwnedGames/v1/"
# Apesar do nome, traz todas as desbloqueadas e funciona com o perfil privado.
UNLOCKED_URL = f"{SERVICE_URL}/GetTopAchievementsForGames/v1/"
ACHIEVEMENTS_URL = f"{SERVICE_URL}/GetGameAchievements/v1/"
COVER_URL = "https://cdn.cloudflare.steamstatic.com/steam/apps/{app_id}/library_600x900.jpg"
# O endereço antigo, em steamcommunity/public, não tem os ícones de algumas conquistas.
ICON_URL = "https://shared.akamai.steamstatic.com/community_assets/images/apps/{app_id}/{icon}"
LANGUAGE = "brazilian"
# Limita o tamanho da URL e da resposta, que traz também os textos de cada conquista.
APPS_PER_REQUEST = 100
# Sem um limite explícito a Steam devolve só algumas por jogo.
MAX_ACHIEVEMENTS = 10_000
REUSE_SECONDS = 600
# A Steam usa 0 ou 2 de janeiro de 1970 quando não sabe a data da última sessão.
UNKNOWN_DATE = 86_400
# O que aparece ao ler uma resposta em formato inesperado.
MALFORMED = (ValueError, KeyError, TypeError, AttributeError)


class SteamUnavailable(Exception):
    pass


class SteamAccessDenied(Exception):
    """A chave ou o SteamID foram recusados."""


class PrivateProfile(Exception):
    pass


class OwnedGame(NamedTuple):
    app_id: int
    title: str
    minutes_played: int
    minutes_last_two_weeks: int
    last_played_at: datetime | None

    @property
    def hours_played(self) -> float:
        # O mínimo evita que uma sessão curta apareça como nunca jogada.
        return max(round(self.minutes_played / 60, 1), 0.1) if self.minutes_played else 0

    @property
    def cover_url(self) -> str:
        return COVER_URL.format(app_id=self.app_id)


class AchievementCount(NamedTuple):
    unlocked: int
    total: int


class SteamAchievement(NamedTuple):
    name: str
    description: str | None
    icon_url: str | None
    locked_icon_url: str | None
    hidden: bool
    archived: bool
    global_percent: float | None


def _hides_key(record: logging.LogRecord) -> bool:
    return API_HOST not in record.getMessage()


# A Steam só aceita a chave na URL, e o httpx registra a URL de cada chamada.
logging.getLogger("httpx").addFilter(_hides_key)


class SteamClient:
    def __init__(
        self, api_key: str, steam_id: str, transport: httpx.BaseTransport | None = None
    ) -> None:
        self._key = api_key
        self._steam_id = steam_id
        self._http = httpx.Client(timeout=20, transport=transport)
        self._last: tuple[float, list[OwnedGame]] | None = None

    def owned_games(self, *, reuse_recent: bool = False) -> list[OwnedGame]:
        if reuse_recent and self._last and time.monotonic() - self._last[0] < REUSE_SECONDS:
            return self._last[1]
        games = self._fetch()
        self._last = (time.monotonic(), games)
        return games

    def achievement_counts(self, app_ids: Iterable[int]) -> dict[int, AchievementCount | None]:
        """None quando o jogo não tem conquistas. Jogos que a Steam não devolver ficam de fora."""
        return {
            app_id: count
            for batch in batched(app_ids, APPS_PER_REQUEST)
            for app_id, count in self._fetch_counts(batch).items()
        }

    def unlocked_achievements(self, app_id: int) -> list[SteamAchievement]:
        try:
            [game] = self._unlocked_by_game([app_id])
            return [_to_achievement(app_id, item) for item in game.get("achievements", [])]
        except MALFORMED:
            raise SteamUnavailable from None

    def all_achievements(self, app_id: int) -> list[SteamAchievement]:
        body = self._get(ACHIEVEMENTS_URL, {"appid": app_id, "language": LANGUAGE})
        try:
            return [
                _to_achievement(app_id, item, prefix="localized_")
                for item in body.get("achievements", [])
            ]
        except MALFORMED:
            raise SteamUnavailable from None

    def _fetch(self) -> list[OwnedGame]:
        params = {
            "steamid": self._steam_id,
            "include_appinfo": "true",
            "include_played_free_games": "true",
            # Sem isto a Steam omite jogos com "recursos de perfil limitados".
            "skip_unvetted_apps": "false",
        }
        body = self._get(OWNED_GAMES_URL, params)
        if not body:
            raise PrivateProfile
        try:
            return [_to_owned_game(game) for game in body.get("games", [])]
        except MALFORMED:
            raise SteamUnavailable from None

    def _fetch_counts(self, app_ids: Iterable[int]) -> dict[int, AchievementCount | None]:
        try:
            return {game["appid"]: _to_count(game) for game in self._unlocked_by_game(app_ids)}
        except MALFORMED:
            raise SteamUnavailable from None

    def _unlocked_by_game(self, app_ids: Iterable[int]) -> list[dict[str, Any]]:
        params = {
            "steamid": self._steam_id,
            "language": LANGUAGE,
            "max_achievements": MAX_ACHIEVEMENTS,
            **{f"appids[{index}]": app_id for index, app_id in enumerate(app_ids)},
        }
        return self._get(UNLOCKED_URL, params).get("games", [])

    def _get(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        # `from None`: a mensagem dos erros do httpx traz a URL, e nela a chave.
        try:
            response = self._http.get(url, params={"key": self._key, **params})
            if response.status_code in (httpx.codes.UNAUTHORIZED, httpx.codes.FORBIDDEN):
                raise SteamAccessDenied
            body = response.raise_for_status().json()["response"]
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            raise SteamUnavailable from None
        if not isinstance(body, dict):
            raise SteamUnavailable
        return body


def _to_owned_game(game: dict[str, Any]) -> OwnedGame:
    last_played = game.get("rtime_last_played", 0)
    return OwnedGame(
        app_id=game["appid"],
        # Jogos retirados da loja podem vir sem nome.
        title=(game.get("name") or f"App {game['appid']}")[:300],
        minutes_played=game.get("playtime_forever", 0),
        minutes_last_two_weeks=game.get("playtime_2weeks", 0),
        last_played_at=(
            datetime.fromtimestamp(last_played, UTC) if last_played > UNKNOWN_DATE else None
        ),
    )


def _to_count(game: dict[str, Any]) -> AchievementCount | None:
    total = game.get("total_achievements")
    return AchievementCount(len(game.get("achievements", [])), total) if total else None


def _to_achievement(app_id: int, item: dict[str, Any], prefix: str = "") -> SteamAchievement:
    percent = item.get("player_percent_unlocked")
    return SteamAchievement(
        name=item[f"{prefix}name"],
        description=item.get(f"{prefix}desc") or None,
        icon_url=_icon_url(app_id, item.get("icon")),
        locked_icon_url=_icon_url(app_id, item.get("icon_gray")),
        hidden=item.get("hidden", False),
        archived=item.get("archived", False),
        global_percent=float(percent) if percent else None,
    )


def _icon_url(app_id: int, icon: str | None) -> str | None:
    return ICON_URL.format(app_id=app_id, icon=icon) if icon else None
