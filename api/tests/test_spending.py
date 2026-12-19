import uuid

import pytest

URL = "/api/spending"
PURCHASES = f"{URL}/purchases"


@pytest.fixture
def game(client):
    return client.post("/api/games", json={"title": "Celeste", "platform": "PC"}).json()


@pytest.fixture
def buy(client):
    def _buy(**fields):
        response = client.post(PURCHASES, json={"title": "Celeste", "amount_cents": 5990} | fields)
        assert response.status_code == 201, response.text
        return response.json()

    return _buy


def test_starts_empty(client):
    assert client.get(URL).json() == {"monthly_limit_cents": None, "purchases": []}


def test_only_title_and_amount_are_required(client, buy):
    purchase = buy()

    assert (purchase["kind"], purchase["amount_cents"]) == ("game", 5990)
    assert purchase["game_id"] is purchase["purchased_on"] is purchase["store"] is None
    assert client.get(URL).json()["purchases"] == [purchase]


def test_free_game_is_a_purchase_of_zero(buy, game):
    assert buy(game_id=game["id"], amount_cents=0)["amount_cents"] == 0


def test_replace_changes_every_field(client, buy, game):
    purchase = buy(store="Steam", purchased_on="2026-12-18", note="promoção")
    data = {
        "title": "Farewell",
        "amount_cents": 1000,
        "kind": "dlc",
        "game_id": game["id"],
        "platform": " PC ",
    }

    replaced = client.put(f"{PURCHASES}/{purchase['id']}", json=data).json()

    assert (replaced["title"], replaced["kind"], replaced["platform"]) == ("Farewell", "dlc", "PC")
    assert replaced["game_id"] == game["id"]
    assert (replaced["store"], replaced["purchased_on"], replaced["note"]) == (None, None, "")
    assert client.get(URL).json()["purchases"] == [replaced]


def test_removing_the_game_keeps_the_purchase(client, buy, game):
    purchase = buy(game_id=game["id"], platform="PC")

    assert client.delete(f"/api/games/{game['id']}").status_code == 204

    [kept] = client.get(URL).json()["purchases"]
    assert kept == purchase | {"game_id": None}


def test_delete_purchase(client, buy):
    purchase = buy()

    assert client.delete(f"{PURCHASES}/{purchase['id']}").status_code == 204
    assert client.get(URL).json()["purchases"] == []


@pytest.mark.parametrize(
    "fields",
    [
        {"amount_cents": -1},
        {"amount_cents": 59.9},
        {"amount_cents": 100_000_001},
        {"title": "  "},
        {"kind": "aluguel"},
        {"store": ""},
        {"purchased_on": "0002-01-01"},
        {"kind": "subscription", "game_id": str(uuid.uuid4())},
    ],
)
def test_invalid_purchase_is_rejected(client, fields):
    body = {"title": "Celeste", "amount_cents": 5990} | fields

    assert client.post(PURCHASES, json=body).status_code == 422


def test_unknown_game_or_purchase_is_404(client, buy):
    data = {"title": "Celeste", "amount_cents": 0}
    with_unknown_game = data | {"game_id": str(uuid.uuid4())}
    unknown, known = (f"{PURCHASES}/{id}" for id in (uuid.uuid4(), buy()["id"]))

    responses = [
        client.post(PURCHASES, json=with_unknown_game),
        client.put(known, json=with_unknown_game),
        client.put(unknown, json=data),
        client.delete(unknown),
    ]

    assert [response.status_code for response in responses] == [404] * 4
    assert responses[0].json()["detail"] == "Esse jogo não está na sua biblioteca."
    assert responses[3].json()["detail"] == "Esse gasto não existe mais."


def test_monthly_limit_can_be_set_changed_and_removed(client):
    for cents in (20_000, 15_000, None, None):
        response = client.put(f"{URL}/limit", json={"monthly_limit_cents": cents})

        assert response.json() == {"monthly_limit_cents": cents}
        assert client.get(URL).json()["monthly_limit_cents"] == cents


@pytest.mark.parametrize("cents", [0, -1, 100_000_001])
def test_invalid_monthly_limit_is_rejected(client, cents):
    response = client.put(f"{URL}/limit", json={"monthly_limit_cents": cents})

    assert response.status_code == 422
