import logging
import uuid
from datetime import UTC, datetime

import httpx
import pytest
from sqlalchemy import event

from app.achievements.service import refresh_counts
from app.agent.tools import describe_game
from app.models import Game
from app.steam import service as steam_service
from app.steam.client import SteamAccessDenied, SteamClient, SteamUnavailable

KEY = "chave-secreta"
OLD = datetime(2020, 1, 1, tzinfo=UTC)


def achievement(name: str, percent: str | None, **extra) -> dict:
    return {
        "name": name,
        "desc": f"Descrição de {name}",
        "icon": f"{name}.jpg",
        "icon_gray": f"{name}_gray.jpg",
        "hidden": False,
        "player_percent_unlocked": percent,
        **extra,
    }


def localized(item: dict) -> dict:
    """O mesmo item no formato de GetGameAchievements."""
    renamed = {"name": "localized_name", "desc": "localized_desc"}
    return {renamed.get(key, key): value for key, value in item.items()}


class FakeSteam:
    def __init__(self):
        self.every = {
            1: [
                achievement("Comum", "80.5"),
                achievement("Rara", "1.5"),
                achievement("Quase lá", "40.0"),
                achievement("Difícil", "3.0"),
                achievement("Final", "20.0", hidden=True),
            ]
        }
        self.unlocked = {1: ["Comum", "Rara"]}
        self.reply: httpx.Response | Exception | None = None
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if isinstance(self.reply, Exception):
            raise self.reply
        if self.reply:
            return self.reply
        params = request.url.params
        if "GetGameAchievements" in request.url.path:
            every = self.every.get(int(params["appid"]), [])
            body = {"achievements": [localized(item) for item in every]} if every else {}
        else:
            app_ids = [int(value) for name, value in params.items() if name.startswith("appids[")]
            body = {"games": [self._game(app_id) for app_id in app_ids]}
        return httpx.Response(200, json={"response": body})

    def _game(self, app_id: int) -> dict:
        every = self.every.get(app_id)
        if not every:
            return {"appid": app_id}
        unlocked = [item for item in every if item["name"] in self.unlocked.get(app_id, [])]
        game = {"appid": app_id, "total_achievements": len(every)}
        return game | ({"achievements": unlocked} if unlocked else {})


@pytest.fixture
def steam():
    return FakeSteam()


@pytest.fixture
def steam_client(steam, monkeypatch):
    client = SteamClient(KEY, "76561190000000000", transport=httpx.MockTransport(steam))
    monkeypatch.setattr(steam_service, "steam_client", lambda: client)
    return client


def add(db, **fields) -> Game:
    game = Game(**{"title": "Hades", "platform": "PC", "steam_app_id": 1} | fields)
    db.add(game)
    db.commit()
    return game


def get_achievements(client, game: Game) -> httpx.Response:
    return client.get(f"/api/games/{game.id}/achievements")


def test_refresh_stores_counts(db, steam, steam_client):
    game = add(db)
    without_achievements = add(db, steam_app_id=2, achievements_unlocked=1, achievements_total=9)
    unlinked = add(db, steam_app_id=None)

    refresh_counts(db, steam_client)
    db.commit()
    db.expire_all()

    assert game.achievements == {"unlocked": 2, "total": 5}
    assert without_achievements.achievements is None
    assert unlinked.achievements is None


def test_refresh_counts_games_with_nothing_unlocked(db, steam, steam_client):
    game = add(db)
    steam.unlocked = {}

    refresh_counts(db, steam_client)

    assert game.achievements == {"unlocked": 0, "total": 5}


def test_refresh_does_not_touch_updated_at(db, steam, steam_client):
    game = add(db, updated_at=OLD)

    refresh_counts(db, steam_client)
    db.commit()
    db.expire_all()

    assert game.achievements_unlocked == 2
    assert game.updated_at == OLD


def test_other_changes_still_bump_updated_at(db, steam, steam_client):
    game = add(db, updated_at=OLD)
    game.hours_played = 10

    refresh_counts(db, steam_client)
    db.commit()
    db.expire_all()

    assert (game.hours_played, game.achievements_unlocked) == (10, 2)
    assert game.updated_at > OLD


def test_refresh_batches_requests_and_writes_only_what_changed(db, steam, steam_client):
    steam.every = {app_id: [achievement("Única", "5.0")] for app_id in range(1, 251)}
    db.add_all(
        Game(title=f"Jogo {app_id}", platform="PC", steam_app_id=app_id) for app_id in steam.every
    )
    db.commit()
    statements = []
    event.listen(db.get_bind(), "before_cursor_execute", lambda *args: statements.append(args[2]))

    refresh_counts(db, steam_client)
    db.commit()
    assert len(steam.requests) == 3
    assert len([sql for sql in statements if sql.startswith("UPDATE")]) == 1

    statements.clear()
    refresh_counts(db, steam_client)
    db.commit()
    assert not [sql for sql in statements if sql.startswith("UPDATE")]


def test_refresh_without_linked_games_does_not_call_steam(db, steam, steam_client):
    add(db, steam_app_id=None)

    refresh_counts(db, steam_client)

    assert not steam.requests


@pytest.mark.parametrize(
    ("reply", "error"),
    [
        (httpx.Response(403), SteamAccessDenied),
        (httpx.Response(500), SteamUnavailable),
        (httpx.Response(200, json={"response": {"games": [{}]}}), SteamUnavailable),
    ],
)
def test_refresh_lets_steam_errors_through(db, steam, steam_client, reply, error):
    game = add(db, achievements_unlocked=1, achievements_total=5)
    steam.reply = reply

    with pytest.raises(error):
        refresh_counts(db, steam_client)

    assert game.achievements == {"unlocked": 1, "total": 5}


def test_lists_unlocked_rarest_first_then_closest_locked(client, db, steam, steam_client):
    achievements = get_achievements(client, add(db)).json()

    assert [(item["name"], item["unlocked"]) for item in achievements] == [
        ("Rara", True),
        ("Comum", True),
        ("Quase lá", False),
        ("Conquista secreta", False),
        ("Difícil", False),
    ]
    assert achievements[0] == {
        "name": "Rara",
        "description": "Descrição de Rara",
        "icon_url": "https://shared.akamai.steamstatic.com/community_assets/images/apps/1/Rara.jpg",
        "unlocked": True,
        "hidden": False,
        "global_percent": 1.5,
    }
    assert achievements[2]["icon_url"].endswith("/Quase lá_gray.jpg")


def test_locked_secrets_have_no_spoilers(client, db, steam, steam_client):
    game = add(db)

    response = get_achievements(client, game)
    secret = next(item for item in response.json() if item["hidden"])
    assert (secret["description"], secret["icon_url"]) == (None, None)
    assert "Final" not in response.text

    steam.unlocked[1].append("Final")
    secret = next(item for item in get_achievements(client, game).json() if item["hidden"])
    assert (secret["name"], secret["description"]) == ("Final", "Descrição de Final")


def test_unlocked_count_matches_steam_even_if_the_lists_differ(client, db, steam, steam_client):
    steam.every[1] = [
        achievement("Repetida", "9.0", icon="igual.jpg"),
        achievement("Repetida", "9.0", icon="igual.jpg"),
        achievement("Arquivada", "5.0", archived=True),
        achievement("Sem dados", None),
    ]
    steam._game = lambda app_id: {
        "appid": app_id,
        "total_achievements": 4,
        "achievements": [steam.every[1][0], achievement("Fora da lista", "2.0")],
    }

    achievements = get_achievements(client, add(db)).json()

    assert [(item["name"], item["unlocked"]) for item in achievements] == [
        ("Fora da lista", True),
        ("Repetida", True),
        ("Repetida", False),
        ("Sem dados", False),
    ]


def test_404_without_achievements(client, db, steam, steam_client):
    unlinked = get_achievements(client, add(db, steam_app_id=None))
    empty = get_achievements(client, add(db, steam_app_id=2))
    missing = client.get(f"/api/games/{uuid.uuid4()}/achievements")

    assert (unlinked.status_code, empty.status_code, missing.status_code) == (404, 404, 404)
    assert "não tem conquistas" in unlinked.json()["detail"]


def test_not_configured_is_503(client, db):
    steam_service.steam_client.cache_clear()
    assert get_achievements(client, add(db)).status_code == 503


@pytest.mark.parametrize(
    "reply",
    [
        httpx.Response(401),
        httpx.Response(500),
        httpx.Response(200, text="<html>"),
        httpx.Response(200, json={"response": []}),
        httpx.Response(200, json={"response": {"achievements": [{}]}}),
        httpx.ConnectTimeout(f"falhou em ?key={KEY}"),
    ],
)
def test_steam_failure_is_502_without_leaking_the_key(
    client, db, steam, steam_client, caplog, reply
):
    caplog.set_level(logging.DEBUG)
    steam.reply = reply

    response = get_achievements(client, add(db))

    assert response.status_code == 502
    assert KEY not in response.text + caplog.text


def test_key_is_not_logged_on_success(client, db, steam, steam_client, caplog):
    caplog.set_level(logging.DEBUG)

    assert get_achievements(client, add(db)).status_code == 200
    assert KEY not in caplog.text


def test_ai_sees_achievements_only_when_the_game_has_them(db):
    game = add(db, achievements_unlocked=44, achievements_total=48)

    assert describe_game(game)["achievements"] == "44/48"
    assert "achievements" not in describe_game(add(db, steam_app_id=None))
