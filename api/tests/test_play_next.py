import json

import pytest

from app.agent import llm
from app.agent.llm import Completion
from app.agent.tracing import TEXT_LIMIT
from app.config import get_settings
from app.library import service as library
from app.library.schemas import GameCreate
from app.memory import service as memory
from app.models import Game, Recommendation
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


def install_ai(monkeypatch, *replies):
    monkeypatch.setattr(get_settings(), "ai_model", "teste/modelo")
    fake_llm.install(monkeypatch).replies = list(replies)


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


def test_endless_games_only_enter_when_asking_for_company(client, add):
    add("Counter-Strike 2", status="endless", rating=10)
    add("Portal 2", status="playing")
    assert ask(client).json()["game"]["title"] == "Portal 2"
    assert ask(client, mood="Com amigos").json()["game"]["title"] == "Counter-Strike 2"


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


def test_trace_of_an_ai_pick(client, add, monkeypatch):
    add("Celeste", status="playing")
    chosen = add("Portal 2")
    content = pick(chosen).content
    install_ai(monkeypatch, Completion(content, [], input_tokens=900, output_tokens=40))
    result = ask(client).json()
    trace = result["trace"]
    assert (trace["model"], trace["fallback"]) == ("teste/modelo", None)
    assert (trace["input_tokens"], trace["output_tokens"]) == (900, 40)
    assert trace["duration_ms"] >= 0
    assert trace["reply"] == content
    assert trace["candidates"] == [
        {
            "game_id": trace["candidates"][0]["game_id"],
            "title": "Celeste",
            "score": 1.5,
            "chosen": False,
            "factors": [{"kind": "momentum", "label": "Já começado", "points": 1.5}],
        },
        {
            "game_id": str(chosen.id),
            "title": "Portal 2",
            "score": 0,
            "chosen": True,
            "factors": [],
        },
    ]

    url = f"/api/play-next/{result['id']}/feedback"
    assert client.post(url, json={"accepted": True}).json()["trace"] == trace


def test_trace_when_ai_is_off(client, add):
    add("Celeste")
    trace = ask(client).json()["trace"]
    assert (trace["fallback"], trace["model"], trace["reply"]) == ("not_configured", None, None)
    assert [item["chosen"] for item in trace["candidates"]] == [True]


def test_trace_when_ai_is_unavailable(client, add, monkeypatch):
    install_ai(monkeypatch, llm.AiUnavailable("chave abc123 recusada"))
    add("Celeste")
    response = ask(client)
    trace = response.json()["trace"]
    assert (trace["fallback"], trace["model"]) == ("unavailable", "teste/modelo")
    assert trace["reply"] is None
    assert "abc123" not in response.text


def test_trace_keeps_an_invalid_reply(client, add, monkeypatch):
    text = "não sei " * TEXT_LIMIT
    install_ai(monkeypatch, Completion(text, [], input_tokens=900, output_tokens=40))
    add("Celeste")
    trace = ask(client).json()["trace"]
    assert trace["fallback"] == "invalid_reply"
    assert trace["reply"] == text[:TEXT_LIMIT]
    assert trace["input_tokens"] == 900


def test_trace_shows_why_a_game_lost_points(client, add):
    add("Hades")
    rejected = ask(client).json()
    client.post(f"/api/play-next/{rejected['id']}/feedback", json={"accepted": False})
    add("Celeste")
    first, last = ask(client).json()["trace"]["candidates"]
    assert (first["title"], first["chosen"]) == ("Celeste", True)
    assert (last["title"], last["score"]) == ("Hades", -1.5)
    assert last["factors"] == [{"kind": "rejected", "label": "Recusado há pouco", "points": -1.5}]


def test_old_recommendation_has_no_trace(client, db, add):
    old = Recommendation(
        game_id=add("Celeste").id,
        reason="Boa pra hoje.",
        source="rules",
        based_on={"games": [], "memories": []},
    )
    db.add(old)
    db.commit()
    response = client.post(f"/api/play-next/{old.id}/feedback", json={"accepted": True})
    assert response.status_code == 200
    assert response.json()["trace"] is None
