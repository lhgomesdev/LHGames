import pytest
from sqlalchemy.orm import Session

from app.library import service as library
from app.library.schemas import GameCreate
from app.models import ChatMessage, Game, Memory, Proposal

GAME = GameCreate(title="Hades", platform="PC", igdb_id=1, genres=["RPG"])


@pytest.fixture
def propose(db: Session):
    def create(kind: str, payload: dict) -> Proposal:
        message = ChatMessage(role="assistant", content="Confirma?")
        db.add(message)
        db.flush()
        proposal = Proposal(message_id=message.id, kind=kind, payload=payload)
        db.add(proposal)
        db.commit()
        return proposal

    return create


@pytest.fixture
def hades(db) -> Game:
    return library.add_game(db, GAME)


def update_payload(game: Game, **changes) -> dict:
    return {"game_id": str(game.id), "title": game.title, "cover_url": None, "changes": changes}


def confirm(client, proposal: Proposal, payload: dict | None = None):
    body = None if payload is None else {"payload": payload}
    return client.post(f"/api/proposals/{proposal.id}/confirm", json=body)


def test_confirm_adds_game_once(client, db, propose):
    proposal = propose("add_game", GAME.model_dump(mode="json"))
    response = confirm(client, proposal)
    assert response.status_code == 200
    assert response.json()["status"] == "confirmed"
    db.refresh(proposal)
    assert proposal.resolved_at is not None

    assert confirm(client, proposal).status_code == 409
    assert [game.title for game in library.list_games(db)] == ["Hades"]


def test_second_confirmation_loses_even_with_stale_state(client, db, propose):
    """Simula a corrida: a sessão ainda vê "pending", mas o banco já mudou."""
    proposal = propose("save_memory", {"content": "Gosta de RPG"})
    db.connection().exec_driver_sql("UPDATE proposals SET status = 'confirmed'")
    assert proposal.status == "pending"
    assert confirm(client, proposal).status_code == 409
    assert db.query(Memory).count() == 0


def test_confirm_with_edited_game(client, db, propose):
    proposal = propose("add_game", GAME.model_dump(mode="json"))
    edited = GAME.model_copy(update={"platform": "Switch"}).model_dump(mode="json")
    assert confirm(client, proposal, edited).json()["payload"]["platform"] == "Switch"
    assert library.list_games(db)[0].platform == "Switch"


def test_invalid_edit_changes_nothing(client, db, propose):
    proposal = propose("add_game", GAME.model_dump(mode="json"))
    response = confirm(client, proposal, {**GAME.model_dump(mode="json"), "rating": 11})
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)
    assert proposal.status == "pending"
    assert library.list_games(db) == []


def test_confirm_updates_only_proposed_fields(client, db, propose, hades):
    library.update_game(db, hades.id, library.GameUpdate(rating=9))
    response = confirm(client, propose("update_game", update_payload(hades, status="playing")))
    assert response.json()["payload"]["changes"] == {"status": "playing"}
    assert (hades.status, hades.rating) == ("playing", 9)


def test_edit_cannot_retarget_another_game(client, db, propose, hades):
    other = library.add_game(db, GameCreate(title="Celeste", platform="PC", igdb_id=2))
    proposal = propose("update_game", update_payload(hades, rating=7))
    confirm(client, proposal, update_payload(other, rating=8))
    assert (hades.rating, other.rating) == (8, None)


def test_purchase_of_a_deleted_game_stays_pending(client, db, propose, hades):
    payload = {"title": "Hades", "amount_cents": 719, "game_id": str(hades.id)}
    proposal = propose("add_purchase", payload)
    library.delete_game(db, hades.id)
    assert confirm(client, proposal, {**payload, "game_id": None}).status_code == 404
    db.refresh(proposal)
    assert proposal.status == "pending"
    assert client.get("/api/spending").json()["purchases"] == []


def test_null_change_is_422(client, propose, hades):
    proposal = propose("update_game", update_payload(hades, rating=7))
    assert confirm(client, proposal, {"changes": {"status": None}}).status_code == 422


def test_duplicate_game_is_409_and_stays_pending(client, db, propose, hades):
    proposal = propose("add_game", GAME.model_dump(mode="json"))
    assert confirm(client, proposal).status_code == 409
    db.refresh(proposal)
    assert proposal.status == "pending"
    assert len(library.list_games(db)) == 1


def test_deleted_game_is_404_and_stays_pending(client, db, propose, hades):
    proposal = propose("update_game", update_payload(hades, rating=7))
    library.delete_game(db, hades.id)
    assert confirm(client, proposal).status_code == 404
    db.refresh(proposal)
    assert proposal.status == "pending"


def test_confirm_memory(client, db, propose):
    content = {"content": "Gosta de RPG"}
    assert confirm(client, propose("save_memory", content)).status_code == 200
    assert [(item.content, item.source) for item in db.query(Memory)] == [("Gosta de RPG", "chat")]
    assert confirm(client, propose("save_memory", content)).status_code == 409


def test_dismiss(client, db, propose):
    proposal = propose("save_memory", {"content": "Gosta de RPG"})
    url = f"/api/proposals/{proposal.id}/dismiss"
    assert client.post(url).json()["status"] == "dismissed"
    assert client.post(url).status_code == 409
    assert confirm(client, proposal).status_code == 409
    assert db.query(Memory).count() == 0


def test_missing_proposal_is_404(client):
    url = "/api/proposals/00000000-0000-0000-0000-000000000000"
    assert client.post(f"{url}/confirm").status_code == 404
    assert client.post(f"{url}/dismiss").status_code == 404
