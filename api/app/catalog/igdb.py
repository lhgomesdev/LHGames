"""Cliente da IGDB v4 (https://api-docs.igdb.com)."""

import re
import time
from datetime import UTC, datetime, timedelta
from itertools import batched
from typing import Any

import httpx

from app.catalog.schemas import CatalogGame

TOKEN_URL = "https://id.twitch.tv/oauth2/token"
API_URL = "https://api.igdb.com/v4"
IMAGE_URL = "https://images.igdb.com/igdb/image/upload"
GAME_FIELDS = (
    "fields name, summary, first_release_date, cover.image_id, artworks.image_id, "
    "screenshots.image_id, genres.name, platforms.name, "
    "total_rating_count, hypes;"
)
# Jogo principal, expansão independente, remake, remaster, versão expandida e port.
# Ficam de fora DLCs, mods, pacotes e atualizações.
GAME_TYPES = "(0,4,8,9,10,11)"
# A ordem da IGDB mistura homônimos obscuros; busca mais e reordena por popularidade.
SEARCH_POOL = 50
STEAM_SOURCE = 1
MAX_ROWS = 500
# Um id da Steam pode ter mais de um registro; o lote menor deixa folga até MAX_ROWS.
STEAM_BATCH = 250
# A IGDB aceita 4 chamadas por segundo.
BATCH_PAUSE = 0.25
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)

# A IGDB só responde em inglês. Gênero fora da lista aparece como veio.
GENRES_PT = {
    "Adventure": "Aventura",
    "Card & Board Game": "Cartas e tabuleiro",
    "Fighting": "Luta",
    "Hack and slash/Beat 'em up": "Hack and slash",
    "Music": "Música",
    "Platform": "Plataforma",
    "Point-and-click": "Point-and-click",
    "Puzzle": "Quebra-cabeça",
    "Quiz/Trivia": "Quiz",
    "Racing": "Corrida",
    "Real Time Strategy (RTS)": "Estratégia em tempo real",
    "Role-playing (RPG)": "RPG",
    "Shooter": "Tiro",
    "Simulator": "Simulação",
    "Sport": "Esporte",
    "Strategy": "Estratégia",
    "Tactical": "Tático",
    "Turn-based strategy (TBS)": "Estratégia em turnos",
}


class IgdbClient:
    """Falhas de rede ou HTTP sobem como `httpx.HTTPError`."""

    def __init__(
        self, client_id: str, client_secret: str, transport: httpx.BaseTransport | None = None
    ) -> None:
        self._client_id = client_id
        self._client_secret = client_secret
        self._http = httpx.Client(timeout=10, transport=transport)
        self._token = ""
        self._token_expires_at = 0.0

    def search(self, query: str, limit: int) -> list[CatalogGame]:
        # Aspas, barra e ponto e vírgula são sintaxe da consulta e não ajudam a busca.
        text = " ".join(re.sub(r'["\\;]', " ", query).split())
        if not text:
            return []
        # version_parent = null descarta edições especiais do mesmo jogo.
        only_games = f"version_parent = null & game_type = {GAME_TYPES}"
        games = self._query(
            "games",
            f'{GAME_FIELDS} search "{text}"; where {only_games}; limit {SEARCH_POOL};',
        )
        if not games:
            # A busca não cobre todo nome alternativo, ex.: "Tom Clancy's Rainbow Six Siege".
            games = self._query(
                "games",
                f'{GAME_FIELDS} where alternative_names.name ~ *"{text}"* & {only_games}; '
                f"limit {SEARCH_POOL};",
            )
        games.sort(key=lambda game: (game["name"].casefold() != text.casefold(), -_interest(game)))
        return self._with_hours(games[:limit])

    def get(self, igdb_id: int) -> list[CatalogGame]:
        return self._with_hours(self._query("games", f"{GAME_FIELDS} where id = {igdb_id};"))

    def get_by_steam_ids(self, steam_ids: list[int]) -> dict[int, CatalogGame]:
        fields = GAME_FIELDS.removeprefix("fields ").removesuffix(";").split(", ")
        rows: list[dict[str, Any]] = []
        for batch in batched(steam_ids, STEAM_BATCH):
            uids = ",".join(f'"{steam_id}"' for steam_id in batch)
            rows += self._query(
                "external_games",
                f"fields uid, {', '.join(f'game.{field}' for field in fields)}; "
                f"where external_game_source = {STEAM_SOURCE} & uid = ({uids}); "
                f"limit {MAX_ROWS};",
            )
            time.sleep(BATCH_PAUSE)

        found: dict[int, dict[str, Any]] = {}
        for row in rows:
            # Um registro pode apontar para um jogo já apagado, que vem só como número.
            if not isinstance(game := row.get("game"), dict):
                continue
            current = found.get(int(row["uid"]))
            if not current or _interest(game) > _interest(current):
                found[int(row["uid"])] = game

        unique = {game["id"]: game for game in found.values()}
        games = {game.igdb_id: game for game in self._with_hours(list(unique.values()))}
        return {steam_id: games[game["id"]] for steam_id, game in found.items()}

    def _with_hours(self, games: list[dict[str, Any]]) -> list[CatalogGame]:
        hours = self._hours_to_beat([game["id"] for game in games])
        return [_to_catalog_game(game, hours.get(game["id"])) for game in games]

    def _hours_to_beat(self, ids: list[int]) -> dict[int, float]:
        rows: list[dict[str, Any]] = []
        for batch in batched(ids, MAX_ROWS):
            rows += self._query(
                "game_time_to_beats",
                "fields game_id, hastily, normally, completely; "
                f"where game_id = ({','.join(map(str, batch))}); limit {len(batch)};",
            )
        seconds = {
            row["game_id"]: row.get("normally") or row.get("hastily") or row.get("completely")
            for row in rows
        }
        return {game_id: round(value / 3600, 1) for game_id, value in seconds.items() if value}

    def _query(self, endpoint: str, body: str) -> list[dict[str, Any]]:
        response = self._post(endpoint, body)
        if response.status_code == httpx.codes.UNAUTHORIZED:
            self._token = ""
            response = self._post(endpoint, body)
        return response.raise_for_status().json()

    def _post(self, endpoint: str, body: str) -> httpx.Response:
        headers = {"Client-ID": self._client_id, "Authorization": f"Bearer {self._access_token()}"}
        return self._http.post(f"{API_URL}/{endpoint}", content=body, headers=headers)

    def _access_token(self) -> str:
        if not self._token or time.monotonic() >= self._token_expires_at:
            # No corpo, e não na URL, para o segredo não aparecer em logs.
            response = self._http.post(
                TOKEN_URL,
                data={
                    "client_id": self._client_id,
                    "client_secret": self._client_secret,
                    "grant_type": "client_credentials",
                },
            )
            data = response.raise_for_status().json()
            self._token = data["access_token"]
            self._token_expires_at = time.monotonic() + data["expires_in"] - 60
        return self._token


def _to_catalog_game(game: dict[str, Any], hours_to_beat: float | None) -> CatalogGame:
    released = game.get("first_release_date")
    backdrops = game.get("artworks") or game.get("screenshots") or []
    return CatalogGame(
        igdb_id=game["id"],
        title=game["name"],
        cover_url=_image_url(game.get("cover"), "cover_big_2x"),
        backdrop_url=_image_url(backdrops[0] if backdrops else None, "1080p"),
        summary=game.get("summary"),
        genres=[GENRES_PT.get(genre["name"], genre["name"]) for genre in game.get("genres", [])],
        platforms=[platform["name"] for platform in game.get("platforms", [])],
        # Soma em vez de fromtimestamp, que falha no Windows para datas antes de 1970.
        release_year=(EPOCH + timedelta(seconds=released)).year if released is not None else None,
        hours_to_beat=hours_to_beat,
    )


def _interest(game: dict[str, Any]) -> int:
    """Avaliações mais expectativa, para jogos ainda em teste não perderem para homônimos."""
    return (game.get("total_rating_count") or 0) + (game.get("hypes") or 0)


def _image_url(image: dict[str, Any] | None, size: str) -> str | None:
    return f"{IMAGE_URL}/t_{size}/{image['image_id']}.jpg" if image else None
