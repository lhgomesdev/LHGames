import json
import uuid
from dataclasses import replace
from types import SimpleNamespace

import pytest

from app.agent import llm
from app.agent.chat import MAX_TOOL_STEPS, NO_CARDS_FALLBACK
from app.agent.claims import promises_cards
from app.agent.schemas import AddGamePayload
from app.catalog import service as catalog
from app.catalog.schemas import CatalogGame
from app.library import service as library
from app.library.schemas import GameCreate
from app.memory import service as memory
from tests import fake_llm
from tests.fake_llm import FakeLlm, calls, says

HADES = CatalogGame(
    igdb_id=1,
    title="Hades",
    cover_url="https://exemplo/hades.jpg",
    genres=["RPG"],
    platforms=["PC", "Nintendo Switch"],
    hours_to_beat=22,
)
ADD_HADES = {"igdb_id": 1, "title": "Hades", "platform": "pc", "status": "backlog"}


@pytest.fixture
def ai(monkeypatch) -> FakeLlm:
    monkeypatch.setattr(catalog, "search", lambda db, query, limit=8: [HADES])
    monkeypatch.setattr(catalog, "get", lambda db, igdb_id: HADES if igdb_id == 1 else None)
    return fake_llm.install(monkeypatch)


def send(client, content="oi"):
    return client.post("/api/chat/messages", json={"content": content})


def system_context(ai: FakeLlm) -> dict:
    prompt = ai.calls[-1]["messages"][0]["content"]
    return json.loads(prompt[prompt.index('{"hoje"') :])


def test_trace_records_tools_errors_and_tokens(client, ai):
    reply = calls("propose_add_game", {**ADD_HADES, "platform": "PS5"})
    ai.replies = [replace(reply, input_tokens=100, output_tokens=20), says("Em qual plataforma?")]

    trace = send(client).json()["trace"]

    first, last = trace["steps"]
    [tool] = first["tools"]
    assert (first["input_tokens"], first["output_tokens"], last["tools"]) == (100, 20, [])
    assert (tool["name"], tool["ok"]) == ("propose_add_game", False)
    assert "PC, Nintendo Switch" in tool["result"]
    question, answer = client.get("/api/chat/messages").json()
    assert (question["trace"], answer["trace"]) == (None, trace)


def test_promised_cards_without_tools_are_requested_again(client, ai):
    ai.replies = [
        says("Montei os cartões, é só conferir aí embaixo."),
        calls("propose_add_game", ADD_HADES),
        says("Agora sim, confirma o cartão."),
    ]

    answer = send(client, "tenho Hades no PC").json()

    assert len(answer["proposals"]) == 1
    assert [step["corrected"] for step in answer["trace"]["steps"]] == [True, False, False]


def test_pending_card_does_not_hide_a_false_promise(client, ai):
    ai.replies = [
        calls("propose_add_game", ADD_HADES),
        says("Confirma o cartão."),
        says("Guardei aqui. É só confirmar o cartão aí embaixo para eu lembrar disso."),
        calls("propose_memory", {"content": "Joga The Last of Us com a namorada"}),
        says("Agora sim, confirma o cartão."),
    ]
    send(client, "tenho Hades no PC")

    answer = send(client, "vou jogar TLOU com a namorada").json()

    assert [item["kind"] for item in answer["proposals"]] == ["save_memory"]


def test_false_promise_never_reaches_the_user(client, ai):
    ai.replies = [says("Montei os cartões!")] * 3

    answer = send(client).json()

    assert answer["content"] == NO_CARDS_FALLBACK
    assert ai.calls[-1]["tool_choice"] == "none"


@pytest.mark.parametrize(
    ("text", "has_pending", "expected"),
    [
        ("Montei os cartões para adicionar todos eles.", False, True),
        ("Preparei tudo. É só conferir e confirmar aí embaixo.", False, True),
        ("Confirma o cartão que está aí embaixo.", True, True),
        ("Guardei aqui que você vai jogar com a namorada.", True, True),
        ("Confirma o cartão do Hades, que está mais acima.", True, False),
        ("Confirma o cartão do Hades.", False, True),
        ("Ainda não guardei nada.", False, False),
        ("Criei o cartão de novo.", True, True),
        ("Quer que eu monte os cartões?", False, False),
        ("Me diz a plataforma que eu crio o cartão.", False, False),
        ("Não criei nenhum cartão ainda.", False, False),
    ],
)
def test_promises_cards(text, has_pending, expected):
    assert promises_cards(text, has_pending=has_pending) is expected


def test_empty_catalog_search_hints_a_shorter_title(client, ai, monkeypatch):
    monkeypatch.setattr(catalog, "search", lambda db, query, limit=8: [])
    ai.replies = [
        calls("search_catalog", {"query": "Tom Clancy's Siege"}),
        says("Não achei."),
    ]

    send(client)

    assert "hint" in ai.tool_results()[0]


def test_not_configured_is_503_and_saves_nothing(client):
    assert send(client).status_code == 503
    assert client.get("/api/chat/messages").json() == []


def test_failure_midway_saves_nothing(client, ai):
    ai.replies = [calls("propose_memory", {"content": "Gosta de RPG"}), llm.AiUnavailable()]
    assert send(client).status_code == 502
    assert client.get("/api/chat/messages").json() == []


def test_conversation_is_saved_in_order_and_sent_back(client, ai):
    ai.replies = [says("Oi!"), says("Claro.")]
    assert send(client, "oi").json()["content"] == "Oi!"
    send(client, "me ajuda?")
    messages = client.get("/api/chat/messages").json()
    expected = [("user", "oi"), ("assistant", "Oi!"), ("user", "me ajuda?")]
    assert [(item["role"], item["content"]) for item in messages[:3]] == expected
    sent = ai.calls[-1]["messages"][1:]
    assert [(item["role"], item["content"]) for item in sent] == expected

    assert client.delete("/api/chat/messages").status_code == 204
    assert client.get("/api/chat/messages").json() == []


def test_add_game_is_only_proposed_with_catalog_data(client, db, ai):
    arguments = {**ADD_HADES, "summary": "Outro", "rating": 9}
    ai.replies = [calls("propose_add_game", arguments), says("Confirma o cartão?")]
    [proposal] = send(client, "tenho Hades no PC").json()["proposals"]
    assert (proposal["kind"], proposal["status"]) == ("add_game", "pending")
    expected = AddGamePayload(
        **HADES.model_dump(exclude={"platforms"}), platform="PC", status="backlog", rating=9
    )
    assert proposal["payload"] == expected.model_dump(mode="json")
    assert library.list_games(db) == []
    assert client.get("/api/chat/messages").json()[1]["proposals"] == [proposal]


@pytest.mark.parametrize(
    ("name", "arguments", "error"),
    [
        ("propose_add_game", {**ADD_HADES, "platform": "PS5"}, "PC, Nintendo Switch"),
        ("propose_add_game", {**ADD_HADES, "igdb_id": 99}, "igdb_id"),
        ("propose_add_game", {**ADD_HADES, "title": "Celeste"}, 'é de \\"Hades\\"'),
        ("propose_add_game", {**ADD_HADES, "rating": 50}, "rating"),
        ("propose_update_game", {"game_id": "x", "changes": {}}, "game_id"),
        ("propose_add_game", {**ADD_HADES, "purchases": [{"amount": -1}]}, "amount"),
        (
            "propose_add_game",
            {**ADD_HADES, "purchases": [{"amount": 1, "purchased_on": "2999-12-21"}]},
            "futuro",
        ),
        ("propose_purchase", {"game_id": str(uuid.uuid4()), "amount": 1}, "propose_add_game"),
        ("propose_memory", "{quebrado", "Argumentos"),
        ("apagar_tudo", {}, "desconhecida"),
    ],
)
def test_errors_go_back_to_the_model(client, ai, name, arguments, error):
    ai.replies = [calls(name, arguments), says("Qual a plataforma?")]
    assert send(client).json()["proposals"] == []
    [result] = ai.tool_results()
    assert error in json.dumps(result, ensure_ascii=False)


def test_short_platform_name_matches_the_catalog(client, ai, monkeypatch):
    game = HADES.model_copy(update={"platforms": ["Mac", "PC (Microsoft Windows)"]})
    monkeypatch.setattr(catalog, "get", lambda db, igdb_id: game)
    ai.replies = [calls("propose_add_game", ADD_HADES), says("Confirma?")]

    [proposal] = send(client).json()["proposals"]

    assert proposal["payload"]["platform"] == "PC (Microsoft Windows)"


def test_catalog_failure_goes_back_to_the_model(client, ai, monkeypatch):
    def fail(*_):
        raise catalog.CatalogUnavailable

    monkeypatch.setattr(catalog, "search", fail)
    ai.replies = [calls("search_catalog", {"query": "hades"}), says("O catálogo caiu.")]
    assert send(client).status_code == 200
    assert "catálogo" in ai.tool_results()[0]["error"]


def test_update_proposal_keeps_only_real_changes(client, db, ai):
    game = library.add_game(db, GameCreate(title="Celeste", platform="PC"))
    changes = {"status": "finished", "platform": "PC"}
    ai.replies = [
        calls("propose_update_game", {"game_id": str(game.id), "changes": changes}),
        calls("propose_update_game", {"game_id": str(game.id), "changes": {"platform": "PC"}}),
        says("Confirma?"),
    ]
    [proposal] = send(client).json()["proposals"]
    assert proposal["payload"] == {
        "game_id": str(game.id),
        "title": "Celeste",
        "cover_url": None,
        "changes": {"status": "finished"},
    }
    assert "Nada a mudar" in ai.tool_results()[1]["error"]
    assert game.status == "backlog"


def test_price_goes_to_purchases_of_the_new_game(client, db, ai):
    bought = {"store": "Steam", "purchased_on": "2026-12-21"}
    purchases = [
        {"amount": 7.19, **bought},
        {"amount": 2.6, "kind": "dlc", "item_name": "Trilha sonora", **bought},
    ]
    ai.replies = [
        calls("propose_add_game", {**ADD_HADES, "purchases": purchases}),
        says("Confirma?"),
    ]
    [proposal] = send(client, "comprei Hades").json()["proposals"]
    assert proposal["payload"]["notes"] == ""
    assert client.get("/api/spending").json()["purchases"] == []

    client.post(f"/api/proposals/{proposal['id']}/confirm", json={"payload": proposal["payload"]})

    [game] = library.list_games(db)
    saved = {item["kind"]: item for item in client.get("/api/spending").json()["purchases"]}
    assert (saved["game"]["amount_cents"], saved["dlc"]["amount_cents"]) == (719, 260)
    assert saved["dlc"]["note"] == "Trilha sonora"
    for item in saved.values():
        assert (item["title"], item["game_id"], item["platform"]) == ("Hades", str(game.id), "PC")
        assert (item["store"], item["purchased_on"]) == ("Steam", "2026-12-21")


def test_price_of_a_game_in_the_library(client, db, ai):
    game = library.add_game(db, GameCreate(title="Celeste", platform="PC"))
    price = {"game_id": str(game.id), "amount": 18.14}
    ai.replies = [calls("propose_purchase", price), says("Confirma?")]
    [proposal] = send(client).json()["proposals"]
    assert proposal["kind"] == "add_purchase"
    confirmed = client.post(f"/api/proposals/{proposal['id']}/confirm")
    assert confirmed.status_code == 200
    [purchase] = client.get("/api/spending").json()["purchases"]
    assert (purchase["amount_cents"], purchase["game_id"]) == (1814, str(game.id))

    ai.replies = [
        calls("propose_purchase", price),
        calls("propose_purchase", {**price, "kind": "dlc"}),
        says("Confirma a DLC?"),
    ]
    assert [item["payload"]["kind"] for item in send(client).json()["proposals"]] == ["dlc"]
    assert "já tem preço" in ai.tool_results()[0]["error"]


def test_game_already_in_library_is_not_proposed_again(client, db, ai):
    library.add_game(db, GameCreate(title="Hades", platform="PC", igdb_id=1))
    ai.replies = [calls("propose_add_game", ADD_HADES), says("Você já tem.")]
    assert send(client).json()["proposals"] == []


def test_duplicate_proposals_and_memories_are_refused(client, db, ai):
    memory.add_memory(db, "Gosta de RPG")
    terror = {"content": "Não gosta de terror"}
    ai.replies = [
        calls("propose_memory", {"content": "gosta de  rpg."}),
        calls("propose_memory", terror),
        calls("propose_memory", terror),
        says("Confirma?"),
        calls("propose_memory", terror),
        says("Já tem um cartão."),
    ]
    assert len(send(client).json()["proposals"]) == 1
    assert send(client).json()["proposals"] == []


def test_prompt_has_memories_counts_and_proposal_status(client, db, ai):
    saved = memory.add_memory(db, "Gosta de RPG")
    library.add_game(db, GameCreate(title="Celeste", platform="PC"))
    ai.replies = [calls("propose_add_game", ADD_HADES), says("Confirma?"), says("Beleza.")]
    [proposal] = send(client).json()["proposals"]
    client.post(f"/api/proposals/{proposal['id']}/dismiss")
    send(client)
    context = system_context(ai)
    assert context["memorias"] == [{"id": str(saved.id), "conteudo": "Gosta de RPG"}]
    assert (context["biblioteca"]["total"], context["biblioteca"]["backlog"]) == (1, 1)
    [described] = context["propostas"]
    assert (described["situacao"], described["dados"]["title"]) == ("dismissed", "Hades")


def test_read_tools(client, db, ai):
    library.add_game(db, GameCreate(title="Celeste", platform="PC"))
    ai.replies = [
        calls("search_library", {"query": "cel"}),
        calls("get_library_stats", ""),
        calls("search_catalog", {"query": "hades"}),
        says("Pronto."),
    ]
    send(client)
    found, stats, catalog_result = ai.tool_results()
    assert found["games"][0]["title"] == "Celeste"
    assert stats["total"] == 1
    assert catalog_result["games"][0]["igdb_id"] == 1


def test_tool_loop_is_bounded(client, ai):
    ai.replies = [calls("get_library_stats", {})] * MAX_TOOL_STEPS + [says("Cansei.")]
    assert send(client).json()["content"] == "Cansei."
    assert ai.calls[-1]["tool_choice"] == "none"


def test_empty_answer(client, ai):
    ai.replies = [says("")]
    assert send(client).status_code == 502
    ai.replies = [calls("propose_memory", {"content": "Gosta de RPG"}), says("")]
    assert "cartão" in send(client).json()["content"]


class TestLlm:
    """O adaptador, com o LiteLLM trocado por um dublê."""

    class RateLimit(Exception):
        pass

    @pytest.fixture
    def provider(self, monkeypatch):
        fake = SimpleNamespace(
            outcomes=[],
            calls=[],
            RateLimitError=self.RateLimit,
            InternalServerError=self.RateLimit,
            ServiceUnavailableError=self.RateLimit,
            APIConnectionError=self.RateLimit,
        )

        def completion(**options):
            fake.calls.append(options)
            outcome = fake.outcomes.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        fake.completion = completion
        settings = SimpleNamespace(ai_enabled=True, ai_model="x/y", ai_api_key="chave")
        monkeypatch.setattr(llm, "get_settings", lambda: settings)
        monkeypatch.setattr(llm, "_litellm", lambda: fake)
        return fake

    def response(self, content):
        message = SimpleNamespace(
            content=content, tool_calls=None, model_dump=lambda **_: {"role": "assistant"}
        )
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    def test_retries_transient_errors(self, provider):
        provider.outcomes = [self.RateLimit(), self.response(" oi ")]
        assert llm.complete([]).content == "oi"
        assert provider.calls[0]["model"] == "x/y"

    def test_gives_up_after_retry(self, provider):
        provider.outcomes = [self.RateLimit(), self.RateLimit()]
        with pytest.raises(llm.AiUnavailable):
            llm.complete([])

    def test_permanent_errors_are_not_retried(self, provider):
        provider.outcomes = [ValueError()]
        with pytest.raises(llm.AiUnavailable):
            llm.complete([])
        assert len(provider.calls) == 1

    def test_malformed_response(self, provider):
        provider.outcomes = [SimpleNamespace(choices=[])]
        with pytest.raises(llm.AiUnavailable):
            llm.complete([])
