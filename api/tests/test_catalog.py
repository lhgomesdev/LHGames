from datetime import timedelta
from urllib.parse import parse_qs

import httpx
import pytest

from app.catalog import igdb as igdb_module
from app.catalog import sample, service
from app.catalog.igdb import IgdbClient
from app.models import CatalogCache, now

HADES = {
    "id": 113112,
    "name": "Hades",
    "summary": "Escape the underworld.",
    "first_release_date": 1600300800,  # 17/09/2020
    "cover": {"id": 1, "image_id": "capa"},
    "artworks": [{"id": 2, "image_id": "arte"}],
    "screenshots": [{"id": 3, "image_id": "tela"}],
    "genres": [{"id": 12, "name": "Role-playing (RPG)"}, {"id": 99, "name": "Novo gênero"}],
    "platforms": [{"id": 6, "name": "PC (Microsoft Windows)"}],
}
BARE = {"id": 7, "name": "Sem dados"}


class FakeIgdb:
    """Responde no lugar da Twitch e da IGDB e guarda o que foi pedido."""

    def __init__(self):
        self.games = [HADES, BARE]
        self.times = [{"id": 1, "game_id": 113112, "hastily": 80000, "normally": 172800}]
        self.external = [{"id": 1, "uid": "1145360", "game": HADES}]
        self.revoked_tokens: set[str] = set()
        self.expires_in = 5000
        self.failure: int | Exception | None = None
        self.logins = 0
        self.queries: list[tuple[str, str]] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if request.url.host == "id.twitch.tv":
            assert parse_qs(request.content.decode()) == {
                "client_id": ["id"],
                "client_secret": ["segredo"],
                "grant_type": ["client_credentials"],
            }
            self.logins += 1
            return httpx.Response(
                200, json={"access_token": f"token-{self.logins}", "expires_in": self.expires_in}
            )

        assert request.headers["Client-ID"] == "id"
        if isinstance(self.failure, Exception):
            raise self.failure
        if self.failure:
            return httpx.Response(self.failure)
        if request.headers["Authorization"].removeprefix("Bearer ") in self.revoked_tokens:
            return httpx.Response(401)
        endpoint = request.url.path.removeprefix("/v4/")
        self.queries.append((endpoint, request.content.decode()))
        rows = {
            "games": self.games,
            "game_time_to_beats": self.times,
            "external_games": self.external,
        }
        return httpx.Response(200, json=rows[endpoint])


@pytest.fixture
def igdb(monkeypatch):
    fake = FakeIgdb()
    client = IgdbClient("id", "segredo", transport=httpx.MockTransport(fake))
    monkeypatch.setattr(service, "igdb_client", lambda: client)
    monkeypatch.setattr(igdb_module, "BATCH_PAUSE", 0)
    return fake


def test_search_maps_igdb_fields(client, igdb):
    hades, bare = client.get("/api/catalog/search", params={"q": "Hades"}).json()

    assert hades == {
        "igdb_id": 113112,
        "title": "Hades",
        "cover_url": "https://images.igdb.com/igdb/image/upload/t_cover_big_2x/capa.jpg",
        "backdrop_url": "https://images.igdb.com/igdb/image/upload/t_1080p/arte.jpg",
        "summary": "Escape the underworld.",
        "genres": ["RPG", "Novo gênero"],
        "platforms": ["PC (Microsoft Windows)"],
        "release_year": 2020,
        "hours_to_beat": 48,
    }
    assert (bare["cover_url"], bare["release_year"], bare["hours_to_beat"]) == (None, None, None)


def test_search_asks_all_times_in_one_query(db, igdb):
    service.search(db, "hades")

    assert [endpoint for endpoint, _ in igdb.queries] == ["games", "game_time_to_beats"]
    assert "where game_id = (113112,7);" in igdb.queries[1][1]


def test_search_puts_exact_title_then_popular_games_first(db, igdb):
    igdb.games = [
        {"id": 1, "name": "Celeste Witch"},
        {"id": 2, "name": "Celeste 64", "hypes": 9},
        {"id": 3, "name": "Celeste"},
    ]

    games = service.search(db, "celeste", limit=2)

    assert [game.title for game in games] == ["Celeste", "Celeste 64"]
    assert "where game_id = (3,2);" in igdb.queries[1][1]


def test_search_falls_back_to_alternative_names(db, igdb):
    igdb.games = []

    assert service.search(db, "tom clancy's rainbow six siege") == []

    [_, (endpoint, body)] = igdb.queries
    assert endpoint == "games"
    assert 'alternative_names.name ~ *"tom clancy\'s rainbow six siege"*' in body


def test_search_text_cannot_escape_the_query(db, igdb):
    service.search(db, 'zelda"; where id = 1; \\')

    body = igdb.queries[0][1]
    assert 'search "zelda where id = 1";' in body
    assert body.count('"') == 2


def test_search_is_cached_by_normalized_text(db, igdb):
    first = service.search(db, "Hades")
    second = service.search(db, "  hades ")

    assert first == second
    assert len(igdb.queries) == 2


def test_expired_cache_is_fetched_again(db, igdb):
    service.search(db, "hades")
    db.query(CatalogCache).update({"expires_at": now() - timedelta(seconds=1)})

    service.search(db, "hades")

    assert len(igdb.queries) == 4
    assert db.query(CatalogCache).one().expires_at > now()


def test_get_uses_cache_and_returns_none_when_missing(db, igdb):
    assert service.get(db, 113112).title == "Hades"
    assert service.get(db, 113112).title == "Hades"
    assert len(igdb.queries) == 2

    igdb.games = []
    assert service.get(db, 1) is None


def test_token_is_reused(db, igdb):
    service.search(db, "hades")
    service.search(db, "celeste")

    assert igdb.logins == 1


def test_token_is_renewed_after_401(db, igdb):
    igdb.revoked_tokens = {"token-1"}

    assert service.search(db, "hades")
    assert igdb.logins == 2


def test_token_is_renewed_when_it_expires(db, igdb):
    igdb.expires_in = 0

    service.search(db, "hades")

    # Com validade zero, cada chamada à IGDB pede um token novo.
    assert igdb.logins > 1


@pytest.mark.parametrize("failure", [401, 429, 500, httpx.ConnectTimeout("lento")])
def test_igdb_failure_is_502(client, igdb, failure):
    igdb.failure = failure

    response = client.get("/api/catalog/search", params={"q": "hades"})

    assert response.status_code == 502
    assert "catálogo" in response.json()["detail"]


def test_steam_ids_map_to_complete_games(db, igdb):
    games = service.get_by_steam_ids(db, [1145360, 999])

    assert games == {1145360: service.get(db, 113112)}
    endpoint, body = igdb.queries[0]
    assert endpoint == "external_games"
    assert "fields uid, game.name, game.summary," in body
    assert 'where external_game_source = 1 & uid = ("1145360","999"); limit 500;' in body


def test_steam_ids_are_cached_one_by_one(db, igdb):
    service.get_by_steam_ids(db, [1145360])
    igdb.queries.clear()

    assert service.get_by_steam_ids(db, [1145360])[1145360].title == "Hades"
    assert igdb.queries == []

    service.get_by_steam_ids(db, [1145360, 999])
    assert '"1145360"' not in igdb.queries[0][1]


def test_expired_steam_cache_is_fetched_again(db, igdb):
    service.get_by_steam_ids(db, [1145360])
    db.query(CatalogCache).update({"expires_at": now() - timedelta(seconds=1)})

    assert service.get_by_steam_ids(db, [1145360])
    assert db.query(CatalogCache).one().expires_at > now()


def test_steam_id_with_many_records_uses_the_best_known_game(db, igdb):
    igdb.external = [
        {"id": 1, "uid": "10", "game": {"id": 1, "name": "Edição obscura"}},
        {"id": 2, "uid": "10", "game": {"id": 2, "name": "Jogo", "total_rating_count": 50}},
        {"id": 3, "uid": "10", "game": 3},
        {"id": 4, "uid": "11", "game": {"id": 2, "name": "Jogo", "total_rating_count": 50}},
        {"id": 5, "uid": "12"},
    ]

    games = service.get_by_steam_ids(db, [10, 11, 12])

    assert {steam_id: game.igdb_id for steam_id, game in games.items()} == {10: 2, 11: 2}


def test_large_steam_library_is_split_in_batches(db, igdb):
    service.get_by_steam_ids(db, list(range(1, 601)))

    endpoints = [endpoint for endpoint, _ in igdb.queries]
    assert endpoints == ["external_games"] * 3 + ["game_time_to_beats"]


def test_steam_ids_without_credentials_or_with_failure(db, igdb, monkeypatch):
    igdb.failure = 500
    with pytest.raises(service.CatalogUnavailable):
        service.get_by_steam_ids(db, [1145360])

    monkeypatch.setattr(service, "igdb_client", lambda: None)
    assert service.get_by_steam_ids(db, [1145360]) == {}


def test_without_credentials_uses_sample(client, db):
    games = client.get("/api/catalog/search", params={"q": "ELDEN"}).json()

    assert [game["title"] for game in games] == ["Elden Ring"]
    assert service.get(db, games[0]["igdb_id"]).title == "Elden Ring"
    assert service.get(db, 999) is None
    assert client.get("/api/catalog/search", params={"q": " "}).json() == []


def test_sample_ids_are_unique_and_negative():
    ids = [game.igdb_id for game in sample.GAMES]

    assert len(set(ids)) == len(ids)
    assert max(ids) < 0
