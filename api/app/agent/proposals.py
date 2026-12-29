import uuid
from typing import Any

from pydantic import BaseModel
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.agent.schemas import AddGamePayload, UpdateGamePayload
from app.library import service as library
from app.library.schemas import GameCreate
from app.memory import service as memory
from app.memory.schemas import MemoryIn
from app.models import Proposal, ProposalKind, ProposalStatus, now
from app.spending import service as spending
from app.spending.schemas import PurchaseData


class ProposalNotFound(Exception):
    pass


class ProposalAlreadyResolved(Exception):
    pass


class DuplicateMemory(Exception):
    pass


PAYLOADS: dict[str, type[BaseModel]] = {
    ProposalKind.ADD_GAME: AddGamePayload,
    ProposalKind.UPDATE_GAME: UpdateGamePayload,
    ProposalKind.ADD_PURCHASE: PurchaseData,
    ProposalKind.SAVE_MEMORY: MemoryIn,
}


def confirm(db: Session, proposal_id: uuid.UUID, edited: dict[str, Any] | None = None) -> Proposal:
    """Aplica a proposta e a marca como confirmada na mesma transação."""
    proposal = _get_proposal(db, proposal_id)
    data = _merge_payload(proposal, edited)
    try:
        _resolve(db, proposal, ProposalStatus.CONFIRMED)
        proposal.payload = dump_payload(data)
        _apply(db, data)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return proposal


def dismiss(db: Session, proposal_id: uuid.UUID) -> Proposal:
    proposal = _get_proposal(db, proposal_id)
    _resolve(db, proposal, ProposalStatus.DISMISSED)
    db.commit()
    return proposal


def dump_payload(data: BaseModel) -> dict[str, Any]:
    # Em `changes`, campo ausente e campo nulo têm significados diferentes.
    return data.model_dump(mode="json", exclude_unset=isinstance(data, UpdateGamePayload))


def _get_proposal(db: Session, proposal_id: uuid.UUID) -> Proposal:
    proposal = db.get(Proposal, proposal_id)
    if not proposal:
        raise ProposalNotFound
    return proposal


def _merge_payload(proposal: Proposal, edited: dict[str, Any] | None) -> BaseModel:
    payload = proposal.payload if edited is None else edited
    if edited is not None and proposal.kind == ProposalKind.UPDATE_GAME:
        # O jogo alvo é sempre o da proposta original; só as mudanças são editáveis.
        payload = {**proposal.payload, "changes": edited.get("changes")}
    elif edited is not None and proposal.kind == ProposalKind.ADD_PURCHASE:
        payload = {**edited, "game_id": proposal.payload["game_id"]}
    return PAYLOADS[proposal.kind].model_validate(payload)


def _resolve(db: Session, proposal: Proposal, status: ProposalStatus) -> None:
    # O UPDATE condicional é atômico: em cliques simultâneos, só um encontra a proposta pendente.
    result = db.execute(
        update(Proposal)
        .where(Proposal.id == proposal.id, Proposal.status == ProposalStatus.PENDING)
        .values(status=status, resolved_at=now())
    )
    if result.rowcount == 0:
        raise ProposalAlreadyResolved


def _apply(db: Session, data: BaseModel) -> None:
    match data:
        case AddGamePayload():
            game = library.add_game(
                db, GameCreate(**data.model_dump(exclude={"purchases"})), commit=False
            )
            for details in data.purchases:
                purchase = PurchaseData(
                    **details.model_dump(),
                    title=game.title,
                    game_id=game.id,
                    platform=game.platform,
                )
                spending.add_purchase(db, purchase, commit=False)
        case UpdateGamePayload():
            library.update_game(db, data.game_id, data.changes, commit=False)
        case PurchaseData():
            spending.add_purchase(db, data, commit=False)
        case MemoryIn():
            if memory.find_duplicate(db, data.content):
                raise DuplicateMemory
            memory.add_memory(db, data.content, source="chat", commit=False)
