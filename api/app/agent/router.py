import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.agent import chat, llm, play_next, proposals
from app.agent.schemas import (
    ChatIn,
    ChatMessageOut,
    ConfirmIn,
    FeedbackIn,
    PlayNextIn,
    ProposalOut,
    RecommendationOut,
)
from app.db import get_db
from app.library.service import DuplicateGame, GameNotFound
from app.models import Proposal

router = APIRouter(tags=["agent"])
Db = Annotated[Session, Depends(get_db)]


@router.get("/chat/messages")
def list_messages(db: Db) -> list[ChatMessageOut]:
    return chat.list_messages(db)


@router.post("/chat/messages")
def send_message(data: ChatIn, db: Db) -> ChatMessageOut:
    try:
        return chat.send(db, data.content)
    except llm.AiNotConfigured as error:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "A IA ainda não foi configurada. Defina AI_MODEL e AI_API_KEY na API.",
        ) from error
    except llm.AiUnavailable as error:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            "A IA não respondeu. Sua mensagem não foi gravada, tente de novo.",
        ) from error


@router.delete("/chat/messages", status_code=status.HTTP_204_NO_CONTENT)
def clear_messages(db: Db) -> None:
    chat.clear(db)


@router.post("/proposals/{proposal_id}/confirm", response_model=ProposalOut)
def confirm_proposal(proposal_id: uuid.UUID, db: Db, data: ConfirmIn | None = None) -> Proposal:
    try:
        return proposals.confirm(db, proposal_id, data.payload if data else None)
    except proposals.ProposalNotFound as error:
        raise _proposal_not_found() from error
    except proposals.ProposalAlreadyResolved as error:
        raise _already_resolved() from error
    except ValidationError as error:
        # Mesmo formato do 422 do FastAPI.
        raise RequestValidationError(error.errors(include_context=False)) from error
    except GameNotFound as error:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Esse jogo não está mais na sua biblioteca."
        ) from error
    except DuplicateGame as error:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Esse jogo já está na sua biblioteca nessa plataforma."
        ) from error
    except proposals.DuplicateMemory as error:
        raise HTTPException(status.HTTP_409_CONFLICT, "Essa memória já existe.") from error


@router.post("/proposals/{proposal_id}/dismiss", response_model=ProposalOut)
def dismiss_proposal(proposal_id: uuid.UUID, db: Db) -> Proposal:
    try:
        return proposals.dismiss(db, proposal_id)
    except proposals.ProposalNotFound as error:
        raise _proposal_not_found() from error
    except proposals.ProposalAlreadyResolved as error:
        raise _already_resolved() from error


@router.post("/play-next")
def recommend(data: PlayNextIn, db: Db) -> RecommendationOut:
    try:
        return play_next.recommend(db, data)
    except play_next.NoCandidates as error:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "Não há mais jogos para sugerir. Adicione algo ao backlog e tente de novo.",
        ) from error


@router.post("/play-next/{recommendation_id}/feedback")
def give_feedback(recommendation_id: uuid.UUID, data: FeedbackIn, db: Db) -> RecommendationOut:
    try:
        return play_next.give_feedback(db, recommendation_id, data.accepted)
    except play_next.RecommendationNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Essa sugestão não existe mais.") from error


def _proposal_not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "Essa proposta não existe mais.")


def _already_resolved() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, "Essa proposta já foi resolvida.")
