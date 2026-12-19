import logging
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session

from app.catalog.schemas import CatalogGame
from app.db import Base
from app.models import Game, GameStatus, SteamSync, now
from app.steam import service
from app.steam.client import OwnedGame, SteamAccessDenied, SteamClient, SteamUnavailable

KEY = "chave-secreta"
PC = "PC (Microsoft Windows)"
HADES = CatalogGame(
    igdb_id=113112,
    title="Hades",
    cover_url="https://igdb/hades.jpg",
    genres=["RPG"],
    platforms=[PC, "Nintendo Switch"],
    release_year=2020,
    hours_to_beat=20,
)


def steam_game(app_id: int, name: str, hours: float = 0, **extra) -> dict:
    return {"appid": app_id, "name": name, "playtime_forever": int(hours * 60), **extra}


class FakeSteam:
    def __init__(self):
        self.games = [
            steam_game(1145360, "Hades (Steam)", 12, rtime_last_played=1_600_300_800),
            steam_game(431960, "Wallpaper Engine", 300),
        ]
        self.reply: httpx.Response | Exception | None = None
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if isinstance(self.reply, Exception):
            raise self.reply
        games = {"response": {"game_count": len(self.games), "games": self.games}}
        return self.reply or httpx.Response(200, json=games)


class FakeCatalog:
    def __init__(self):
        self.matches = {1145360: HADES}
        self.down = False
        self.asked: list[list[int]] = []

    def __call__(self, db, steam_ids):
        self.asked.append(steam_ids)
        if self.down:
            raise service.catalog.CatalogUnavailable
        return {app_id: game for app_id, game in self.matches.items() if app_id in steam_ids}


class FakeAchievements:
    """Marca 1 de 10 em todo jogo vinculado e, se houver `error`, falha depois de gravar."""

    def __init__(self):
        self.error: Exception | None = None
        self.calls = 0

    def __call__(self, db, client):
        self.calls += 1
        for game in db.scalars(select(Game).where(Game.steam_app_id.is_not(None))):
            game.achievements_unlocked, game.achievements_total = 1, 10
        db.flush()
        if self.error:
            raise self.error


@pytest.fixture(autouse=True)
def achievements(monkeypatch):
    fake = FakeAchievements()
    monkeypatch.setattr(service.achievements, "refresh_counts", fake)
    return fake


@pytest.fixture
def steam(monkeypatch):
    fake = FakeSteam()
    client = SteamClient(KEY, "76561190000000000", transport=httpx.MockTransport(fake))
    monkeypatch.setattr(service, "steam_client", lambda: client)
    return fake


@pytest.fixture
def catalog(monkeypatch):
    fake = FakeCatalog()
    monkeypatch.setattr(service.catalog, "get_by_steam_ids", fake)
    return fake


def add(db, **fields) -> Game:
    game = Game(**{"title": "Hades", "platform": PC, "status": GameStatus.PAUSED} | fields)
    db.add(game)
    db.commit()
    return game


def import_games(client, *app_ids: int, status: str = "backlog"):
    games = [{"steam_app_id": app_id, "status": status} for app_id in app_ids]
    return client.post("/api/steam/import", json={"games": games})


def test_lists_matched_games_first(client, steam, catalog):
    hades, wallpaper = client.get("/api/steam/games").json()

    assert hades == {
        "steam_app_id": 1145360,
        "title": "Hades",
        "cover_url": "https://igdb/hades.jpg",
        "hours_played": 12,
        "last_played_at": "2020-09-17T00:00:00Z",
        "igdb_id": 113112,
        "hours_to_beat": 20,
        "suggested_status": "paused",
        "library_game": None,
    }
    assert (wallpaper["title"], wallpaper["igdb_id"]) == ("Wallpaper Engine", None)
    assert "/431960/" in wallpaper["cover_url"]
    assert wallpaper["last_played_at"] is None


def test_asks_steam_for_names_and_free_games(client, steam, catalog):
    client.get("/api/steam/games")

    params = steam.requests[0].url.params
    assert params["steamid"] == "76561190000000000"
    assert params["include_appinfo"] == params["include_played_free_games"] == "true"


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"platform": "Steam", "igdb_id": 113112}, True),
        ({"platform": "pc", "igdb_id": 113112}, True),
        ({"platform": "Nintendo Switch", "igdb_id": 113112}, False),
        ({"platform": "Nintendo Switch", "steam_app_id": 1145360}, True),
        ({"platform": PC, "igdb_id": 1}, False),
    ],
)
def test_finds_the_game_in_the_library(client, db, steam, catalog, fields, expected):
    game = add(db, hours_played=3, **fields)

    found = client.get("/api/steam/games").json()[0]["library_game"]

    assert found == (
        {"id": str(game.id), "status": "paused", "hours_played": 3} if expected else None
    )


@pytest.mark.parametrize(
    ("hours", "recent_minutes", "days_ago", "hours_to_beat", "expected"),
    [
        (0, 0, None, 10, "backlog"),
        (100, 5, 1, 10, "playing"),
        (5, 0, 13, 10, "playing"),
        (5, 0, 15, 10, "paused"),
        (14, 0, 400, 10, "paused"),
        (15, 0, 400, 10, "finished"),
        (900, 0, 400, None, "paused"),
    ],
)
def test_suggested_status(hours, recent_minutes, days_ago, hours_to_beat, expected):
    last_played = None if days_ago is None else now() - timedelta(days=days_ago)
    game = OwnedGame(1, "Jogo", hours * 60, recent_minutes, last_played)

    assert service.suggest_status(game, hours_to_beat) == expected


def test_lists_games_even_without_the_catalog(client, steam, catalog):
    catalog.down = True

    games = client.get("/api/steam/games").json()

    assert {game["title"] for game in games} == {"Hades (Steam)", "Wallpaper Engine"}
    assert all(game["igdb_id"] is None for game in games)


def test_import_adds_games_with_and_without_match(client, db, steam, catalog):
    response = import_games(client, 1145360, 431960, 999)

    assert response.json() == {"added": 2, "updated": 0}
    hades = db.query(Game).filter_by(steam_app_id=1145360).one()
    assert (hades.title, hades.platform, hades.genres) == ("Hades", PC, ["RPG"])
    assert (hades.igdb_id, hades.hours_played, hades.status) == (113112, 12, "backlog")
    wallpaper = db.query(Game).filter_by(steam_app_id=431960).one()
    assert (wallpaper.title, wallpaper.igdb_id) == ("Wallpaper Engine", None)
    assert "/431960/" in wallpaper.cover_url


def test_finished_date_is_the_last_session(client, db, steam, catalog):
    import_games(client, 1145360, status="finished")

    assert db.query(Game).one().finished_at == datetime(2020, 9, 17, tzinfo=UTC)


def test_import_only_links_and_updates_hours_of_existing_games(client, db, steam, catalog):
    game = add(db, igdb_id=113112, platform="Steam", hours_played=3, rating=9, notes="Ótimo")

    assert import_games(client, 1145360, status="dropped").json() == {"added": 0, "updated": 1}

    assert (game.steam_app_id, game.hours_played) == (1145360, 12)
    assert (game.status, game.rating, game.notes) == ("paused", 9, "Ótimo")
    assert game.platform == "Steam"


def test_hours_never_decrease(client, db, steam, catalog):
    game = add(db, steam_app_id=1145360, hours_played=50)

    import_games(client, 1145360)

    assert game.hours_played == 50


def test_repeated_ids_create_one_game(client, db, steam, catalog):
    assert import_games(client, 1145360, 1145360).json() == {"added": 1, "updated": 0}
    assert import_games(client, 1145360).json() == {"added": 0, "updated": 1}
    assert db.query(Game).count() == 1


def test_two_steam_ids_for_the_same_game_create_one(client, db, steam, catalog):
    steam.games.insert(0, steam_game(5, "Hades Demo", 1))
    catalog.matches[5] = HADES

    assert import_games(client, 5, 1145360).json() == {"added": 1, "updated": 0}

    game = db.query(Game).one()
    assert (game.steam_app_id, game.hours_played) == (1145360, 12)
    # Importar a demo de novo não troca o vínculo nem reduz as horas.
    assert import_games(client, 5).json() == {"added": 0, "updated": 1}
    assert (game.steam_app_id, game.hours_played) == (1145360, 12)


def test_import_stops_when_the_catalog_fails(client, db, steam, catalog):
    catalog.down = True

    response = import_games(client, 1145360)

    assert response.status_code == 502
    assert "nada foi importado" in response.json()["detail"]
    assert db.query(Game).count() == 0


def test_import_reuses_the_list_and_large_libraries_need_few_queries(client, db, steam, catalog):
    steam.games = [steam_game(app_id, f"Jogo {app_id}", app_id) for app_id in range(1, 701)]
    client.get("/api/steam/games")
    statements = []
    event.listen(db.get_bind(), "before_cursor_execute", lambda *args: statements.append(args[2]))

    assert import_games(client, *range(1, 701)).json() == {"added": 700, "updated": 0}

    assert len(steam.requests) == 1
    assert len(catalog.asked[-1]) == 700
    assert len(statements) < 10


def test_not_configured_is_503(client):
    assert client.get("/api/steam/games").status_code == 503
    assert import_games(client, 1).status_code == 503


def test_private_profile_explains_what_to_do(client, steam, catalog):
    steam.reply = httpx.Response(200, json={"response": {}})

    response = client.get("/api/steam/games")

    assert response.status_code == 502
    assert "mesma conta" in response.json()["detail"]
    assert "Detalhes dos jogos" in response.json()["detail"]


def test_empty_account_is_an_empty_list(client, steam, catalog):
    steam.reply = httpx.Response(200, json={"response": {"game_count": 0}})

    assert client.get("/api/steam/games").json() == []


@pytest.mark.parametrize(
    "reply",
    [
        httpx.Response(401),
        httpx.Response(500),
        httpx.Response(200, text="<html>"),
        httpx.Response(200, json=[]),
        httpx.ConnectTimeout(f"falhou em ?key={KEY}"),
    ],
)
def test_steam_failure_is_502_without_leaking_the_key(client, steam, catalog, caplog, reply):
    caplog.set_level(logging.DEBUG)
    steam.reply = reply

    response = client.get("/api/steam/games")

    assert response.status_code == 502
    assert KEY not in response.text + caplog.text


def test_key_is_not_logged_on_success(client, steam, catalog, caplog):
    caplog.set_level(logging.DEBUG)

    assert client.get("/api/steam/games").status_code == 200
    assert KEY not in caplog.text


LONG_AGO = datetime(2026, 1, 1, tzinfo=UTC)


def sync(client) -> dict:
    response = client.post("/api/steam/sync")
    assert response.status_code == 200
    return response.json()


def last_sync(db) -> datetime | None:
    return db.scalar(select(SteamSync.synced_at))


def set_last_sync(db, ago: timedelta) -> None:
    db.merge(SteamSync(id=1, synced_at=now() - ago))
    db.commit()


def test_sync_raises_only_the_hours_of_linked_games(client, db, steam):
    linked = add(db, steam_app_id=1145360, hours_played=3, rating=9, notes="boa")
    unlinked = add(db, title="Outro", igdb_id=113112, hours_played=1)

    result = sync(client)

    assert (result["synced"], result["updated"]) == (True, 1)
    assert datetime.fromisoformat(result["synced_at"]) == last_sync(db)
    assert (linked.hours_played, linked.status, linked.rating, linked.notes) == (
        12,
        "paused",
        9,
        "boa",
    )
    assert linked.achievements == {"unlocked": 1, "total": 10}
    assert unlinked.hours_played == 1
    assert db.query(Game).count() == 2


def test_sync_waits_six_hours(client, db, steam, achievements):
    game = add(db, steam_app_id=1145360)
    set_last_sync(db, timedelta(hours=5, minutes=59))

    result = sync(client)

    assert (result["synced"], result["updated"]) == (False, 0)
    assert datetime.fromisoformat(result["synced_at"]) == last_sync(db)
    assert (steam.requests, achievements.calls, game.hours_played) == ([], 0, 0)

    set_last_sync(db, timedelta(hours=6))
    assert sync(client)["synced"] is True
    assert game.hours_played == 12
    assert sync(client)["synced"] is False


@pytest.mark.parametrize("hours", [12, 50])
def test_sync_does_not_touch_games_without_new_hours(client, db, steam, achievements, hours):
    achieved = {"achievements_unlocked": 1, "achievements_total": 10}
    same = add(db, steam_app_id=1145360, hours_played=hours, updated_at=LONG_AGO, **achieved)
    gone = add(db, title="Saiu da conta", steam_app_id=7, updated_at=LONG_AGO, **achieved)

    assert sync(client)["updated"] == 0

    db.refresh(same)
    db.refresh(gone)
    assert same.hours_played == hours
    assert same.updated_at == gone.updated_at == LONG_AGO


@pytest.mark.parametrize("error", [SteamUnavailable, SteamAccessDenied])
def test_achievement_failure_keeps_hours_and_retries_next_time(
    client, db, steam, achievements, error
):
    game = add(db, steam_app_id=1145360)
    achievements.error = error()

    assert sync(client)["updated"] == 1

    db.refresh(game)
    assert (game.hours_played, game.achievements) == (12, None)
    assert last_sync(db) is None

    achievements.error = None
    assert sync(client)["synced"] is True
    assert game.achievements == {"unlocked": 1, "total": 10}


def test_failed_sync_changes_nothing_and_stays_due(client, db, steam):
    game = add(db, steam_app_id=1145360)
    set_last_sync(db, timedelta(days=1))
    before = last_sync(db)
    steam.reply = httpx.Response(500)

    assert client.post("/api/steam/sync").status_code == 502

    assert (game.hours_played, last_sync(db)) == (0, before)


def test_sync_not_configured_is_503(client):
    assert client.post("/api/steam/sync").status_code == 503


def test_simultaneous_first_syncs_do_not_fail(steam, achievements, tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'sync.db'}")
    Base.metadata.create_all(engine)
    with Session(engine) as first, Session(engine) as second:
        add(first, steam_app_id=1145360)

        def merge_after_the_other_tab(row):
            # A outra aba termina entre a consulta e a gravação desta.
            first.rollback()
            service.sync(second)
            first.add(row)

        monkeypatch.setattr(first, "merge", merge_after_the_other_tab)
        result = service.sync(first)

        assert (result.synced, result.updated) == (True, 0)
        assert first.scalars(select(Game.hours_played)).all() == [12]
        assert service.sync(first).synced is False
    engine.dispose()


def test_sync_keeps_hours_edited_while_steam_was_answering(client, db, steam, monkeypatch):
    game = add(db, steam_app_id=1145360, hours_played=3)

    def edit_elsewhere(db, _client):
        db.connection().exec_driver_sql("UPDATE games SET hours_played = 99")

    monkeypatch.setattr(service.achievements, "refresh_counts", edit_elsewhere)

    assert sync(client)["updated"] == 0
    assert game.hours_played == 99


def test_syncing_a_large_library_needs_few_queries(client, db, steam):
    steam.games = [steam_game(app_id, f"Jogo {app_id}", app_id) for app_id in range(1, 171)]
    db.add_all(
        Game(title=f"Jogo {app_id}", platform=PC, steam_app_id=app_id) for app_id in range(1, 171)
    )
    db.commit()
    statements = []
    event.listen(db.get_bind(), "before_cursor_execute", lambda *args: statements.append(args[2]))

    assert sync(client)["updated"] == 170

    assert len(statements) < 12


def test_import_brings_achievements_without_waiting(client, db, steam, catalog):
    set_last_sync(db, timedelta(hours=1))

    import_games(client, 1145360)

    assert db.query(Game).one().achievements == {"unlocked": 1, "total": 10}
    assert sync(client)["synced"] is False


def test_import_survives_achievement_failure_and_makes_the_sync_due(
    client, db, steam, catalog, achievements
):
    set_last_sync(db, timedelta(hours=1))
    achievements.error = SteamUnavailable()

    assert import_games(client, 1145360).json() == {"added": 1, "updated": 0}
    assert db.query(Game).one().achievements is None

    achievements.error = None
    assert sync(client)["synced"] is True
    assert db.query(Game).one().achievements == {"unlocked": 1, "total": 10}
