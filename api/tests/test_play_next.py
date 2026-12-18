import json

import pytest

from app.agent import llm
from app.library import service as library
from app.library.schemas import GameCreate
from app.memory import service as memory
from app.models import Game
from tests import fake_llm
from tests.fake_llm import says


@pytest.fixture
def add(db):
    def create(title: str, **fields) -> Game:
        return library.add_game(db, GameCreate(title=title, platform="PC", **fields))

    return create


def pick(game: Game, **extra):
    return says(json.dumps({"game_id": str(game.id), "reason": "Boa pra hoje.", **extra}))


def ask(client, **body):
    return client.post("/api/play-next", json=body)


def test_rules_when_ai_is_off(client, add):
    hades = add("Hades", genres=["RPG"], status="finished", rating=10)
    add("FIFA", genres=["Esporte"])
    witcher = add("The Witcher 3", genres=["RPG"])
    result = ask(client).json()
    assert (result["source"], result["game"]["id"]) == ("rules", str(witcher.id))
    assert "Hades" in result["reason"]
    assert result["based_on"] == {
        "games": [{"id": str(hades.id), "title": "Hades"}],
        "memories": [],
    }
    assert result["accepted"] is None


def test_only_playable_games_and_exclusions(client, add):
    for status in ("wishlist", "finished", "dropped"):
        add(status, status=status)
    assert ask(client).status_code == 404
    paused = add("Pausado", status="paused")
    assert ask(client).json()["game"]["title"] == "Pausado"
    assert ask(client, exclude_ids=[str(paused.id)]).status_code == 404


def test_ai_pick_keeps_only_known_ids(client, db, add, monkeypatch):
    fake = fake_llm.install(monkeypatch)
    hades = add("Hades", status="finished", rating=10)
    add("Celeste", status="playing")
    chosen = add("Portal 2")
    taste = memory.add_memory(db, "Gosta de puzzle")
    fake.replies = [
        pick(
            chosen,
            game_ids=[str(hades.id), "inventado", str(chosen.id), str(hades.id)],
            memory_ids=[str(taste.id), str(hades.id)],
        )
    ]
    result = ask(client, minutes=60, mood="relaxar").json()
    assert (result["source"], result["game"]["title"]) == ("ai", "Portal 2")
    assert result["based_on"] == {
        "games": [{"id": str(hades.id), "title": "Hades"}],
        "memories": [{"id": str(taste.id), "content": "Gosta de puzzle"}],
    }
    sent = json.loads(fake.calls[0]["messages"][1]["content"])
    assert (sent["minutos"], sent["humor"]) == (60, "relaxar")
    assert "Hades" not in [item["title"] for item in sent["candidatos"]]


@pytest.mark.parametrize(
    "reply",
    [
        llm.AiUnavailable(),
        says("não sei"),
        says(""),
        says('{"game_id": "inventado", "reason": "x"}'),
        says('{"game_id": 3}'),
    ],
)
def test_bad_ai_answers_fall_back_to_rules(client, add, monkeypatch, reply):
    fake_llm.install(monkeypatch).replies = [reply]
    add("Celeste")
    result = ask(client)
    assert result.status_code == 200
    assert result.json()["source"] == "rules"


def test_ai_cannot_pick_an_excluded_game(client, add, monkeypatch):
    fake = fake_llm.install(monkeypatch)
    excluded = add("Celeste", status="playing")
    add("Hades")
    fake.replies = [pick(excluded)]
    assert ask(client, exclude_ids=[str(excluded.id)]).json()["game"]["title"] == "Hades"


def test_json_inside_code_fence(client, add, monkeypatch):
    fake = fake_llm.install(monkeypatch)
    game = add("Celeste")
    fake.replies = [says(f"```json\n{pick(game).content}\n```")]
    assert ask(client).json()["source"] == "ai"


def test_shortlist_is_capped(client, add, monkeypatch):
    fake = fake_llm.install(monkeypatch)
    games = [add(f"Jogo {number:02}") for number in range(15)]
    fake.replies = [pick(games[0])]
    ask(client)
    assert len(json.loads(fake.calls[0]["messages"][1]["content"])["candidatos"]) == 12


def test_feedback_influences_next_suggestion(client, add, monkeypatch):
    add("A")
    add("B")
    first = ask(client).json()
    assert first["game"]["title"] == "A"
    url = f"/api/play-next/{first['id']}/feedback"
    assert client.post(url, json={"accepted": False}).json()["accepted"] is False
    assert ask(client).json()["game"]["title"] == "B"

    fake = fake_llm.install(monkeypatch)
    fake.replies = [llm.AiUnavailable()]
    ask(client)
    sent = json.loads(fake.calls[0]["messages"][1]["content"])
    assert [(item["titulo"], item["resultado"]) for item in sent["sugestoes_recentes"]] == [
        ("A", "recusada")
    ]


def test_feedback_drops_deleted_evidence(client, db, add):
    hades = add("Hades", genres=["RPG"], status="finished", rating=10)
    add("The Witcher 3", genres=["RPG"])
    result = ask(client).json()
    assert result["based_on"]["games"]
    library.delete_game(db, hades.id)
    feedback = client.post(f"/api/play-next/{result['id']}/feedback", json={"accepted": True})
    assert feedback.json()["based_on"]["games"] == []


def test_feedback_for_missing_recommendation(client):
    url = "/api/play-next/00000000-0000-0000-0000-000000000000/feedback"
    assert client.post(url, json={"accepted": True}).status_code == 404
