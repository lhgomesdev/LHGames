"""Cliente da Steam Web API (https://partner.steamgames.com/doc/webapi/IPlayerService)."""

import logging
import time
from datetime import UTC, datetime
from typing import Any, NamedTuple

import httpx

API_HOST = "api.steampowered.com"
OWNED_GAMES_URL = f"https://{API_HOST}/IPlayerService/GetOwnedGames/v1/"
COVER_URL = "https://cdn.cloudflare.steamstatic.com/steam/apps/{app_id}/library_600x900.jpg"
REUSE_SECONDS = 600
# A Steam usa 0 ou 2 de janeiro de 1970 quando não sabe a data da última sessão.
UNKNOWN_DATE = 86_400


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


def _hides_key(record: logging.LogRecord) -> bool:
    return API_HOST not in record.getMessage()


# A Steam só aceita a chave na URL, e o httpx registra a URL de cada chamada.
logging.getLogger("httpx").addFilter(_hides_key)


class SteamClient:
    def __init__(
        self, api_key: str, steam_id: str, transport: httpx.BaseTransport | None = None
    ) -> None:
        self._params = {
            "key": api_key,
            "steamid": steam_id,
            "include_appinfo": "true",
            "include_played_free_games": "true",
            # Sem isto a Steam omite jogos com "recursos de perfil limitados".
            "skip_unvetted_apps": "false",
        }
        self._http = httpx.Client(timeout=20, transport=transport)
        self._last: tuple[float, list[OwnedGame]] | None = None

    def owned_games(self, *, reuse_recent: bool = False) -> list[OwnedGame]:
        if reuse_recent and self._last and time.monotonic() - self._last[0] < REUSE_SECONDS:
            return self._last[1]
        games = self._fetch()
        self._last = (time.monotonic(), games)
        return games

    def _fetch(self) -> list[OwnedGame]:
        # `from None`: a mensagem dos erros do httpx traz a URL, e nela a chave.
        try:
            response = self._http.get(OWNED_GAMES_URL, params=self._params)
            if response.status_code in (httpx.codes.UNAUTHORIZED, httpx.codes.FORBIDDEN):
                raise SteamAccessDenied
            body = response.raise_for_status().json()["response"]
            if not body:
                raise PrivateProfile
            return [_to_owned_game(game) for game in body.get("games", [])]
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            raise SteamUnavailable from None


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
