import uuid

import pytest

GAME = {"title": "Celeste", "platform": "PC", "igdb_id": -3}


@pytest.fixture
def add(client):
    def _add(**fields):
        response = client.post("/api/games", json=GAME | fields)
        assert response.status_code == 201, response.text
        return response.json()

    return _add


def test_add_and_get_game(client, add):
    game = add()

    assert game["status"] == "backlog"
    assert client.get(f"/api/games/{game['id']}").json() == game


def test_same_game_is_only_duplicate_on_same_platform(client, add):
    add()
    add(platform="Nintendo Switch")

    response = client.post("/api/games", json=GAME)

    assert response.status_code == 409
    assert response.json()["detail"] == "Esse jogo já está na sua biblioteca nessa plataforma."


def test_games_without_igdb_id_never_conflict(client, add):
    add(igdb_id=None)
    add(igdb_id=None)

    assert len(client.get("/api/games").json()) == 2


def test_list_filters_by_status_and_title(client, add):
    add(title="Celeste", igdb_id=-3, status="finished")
    add(title="Hades", igdb_id=-2)
    add(title="100% Orange Juice", igdb_id=None)

    def titles(**params):
        return {game["title"] for game in client.get("/api/games", params=params).json()}

    assert titles(status="finished") == {"Celeste"}
    assert titles(q="hAd") == {"Hades"}
    assert titles(q="%") == {"100% Orange Juice"}
    assert client.get("/api/games", params={"status": "outro"}).status_code == 422


def test_status_changes_stamp_dates(client, add):
    url = f"/api/games/{add()['id']}"

    playing = client.patch(url, json={"status": "playing"}).json()
    finished = client.patch(url, json={"status": "finished"}).json()
    replaying = client.patch(url, json={"status": "playing"}).json()

    assert playing["started_at"] and not playing["finished_at"]
    assert finished["finished_at"]
    assert replaying["started_at"] == playing["started_at"]
    assert replaying["finished_at"] is None


def test_update_changes_only_sent_fields(client, add):
    game = add(rating=8, notes="boa trilha", hours_played=3)

    updated = client.patch(f"/api/games/{game['id']}", json={"rating": None}).json()

    assert updated["rating"] is None
    assert (updated["notes"], updated["hours_played"]) == ("boa trilha", 3)


@pytest.mark.parametrize(
    "changes", [{"rating": 11}, {"hours_played": -1}, {"notes": None}, {"title": "Outro"}]
)
def test_invalid_update_is_rejected(client, add, changes):
    assert client.patch(f"/api/games/{add()['id']}", json=changes).status_code == 422


def test_update_to_existing_platform_conflicts(client, add):
    add()
    other = add(platform="Nintendo Switch")

    assert client.patch(f"/api/games/{other['id']}", json={"platform": "PC"}).status_code == 409


def test_delete_game(client, add):
    url = f"/api/games/{add()['id']}"

    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_unknown_game_is_404(client, method):
    body = {"rating": 5} if method == "PATCH" else None

    response = client.request(method, f"/api/games/{uuid.uuid4()}", json=body)

    assert response.status_code == 404
    assert response.json()["detail"] == "Esse jogo não está na sua biblioteca."


def test_stats(client, add):
    add(igdb_id=-1, hours_to_beat=100, hours_played=3)
    add(igdb_id=-2, hours_to_beat=48, hours_played=60, rating=10, status="finished")
    add(igdb_id=-3, hours_played=5, rating=7, status="dropped")

    stats = client.get("/api/games/stats").json()

    assert stats["total"] == 3
    assert stats["by_status"] == {
        "wishlist": 0,
        "backlog": 1,
        "playing": 0,
        "paused": 0,
        "finished": 1,
        "dropped": 1,
        "endless": 0,
    }
    assert (stats["hours_played"], stats["backlog_hours"]) == (68, 100)
    assert stats["average_rating"] == 8.5


def test_stats_of_empty_library(client):
    stats = client.get("/api/games/stats").json()

    assert (stats["total"], stats["hours_played"], stats["average_rating"]) == (0, 0, None)
