import logging
import uuid
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import timedelta
from time import perf_counter
from typing import Any, Literal

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent import llm, prompts, ranking
from app.agent.ranking import Ranked
from app.agent.schemas import (
    BasedOn,
    CandidateTrace,
    FactorTrace,
    Fallback,
    GameRef,
    MemoryRef,
    PlayNextIn,
    RecommendationOut,
    RecommendationTrace,
)
from app.agent.tools import describe_game
from app.agent.tracing import TEXT_LIMIT, elapsed_ms
from app.config import get_settings
from app.library import service as library
from app.library.schemas import GameOut
from app.memory import service as memory
from app.models import Game, GameStatus, Memory, Recommendation, now

logger = logging.getLogger(__name__)

PLAYABLE = {GameStatus.BACKLOG, GameStatus.PAUSED, GameStatus.PLAYING}
SHORTLIST_SIZE = 12
REFERENCE_SIZE = 15
HISTORY_SIZE = 10
REJECTION_WINDOW = timedelta(days=14)
# Há um plano B por regras, então não vale fazer o usuário esperar muito.
AI_TIMEOUT = 20


class NoCandidates(Exception):
    pass


class RecommendationNotFound(Exception):
    pass


class AiPick(BaseModel):
    """Formato exigido da resposta do modelo."""

    game_id: str
    reason: str
    memory_ids: list[str] = []
    game_ids: list[str] = []


@dataclass(frozen=True)
class Choice:
    game: Game
    reason: str
    source: Literal["ai", "rules"]
    game_ids: list[str]
    memory_ids: list[str]


@dataclass(frozen=True)
class AiAnswer:
    """O que voltou da IA, aproveitado ou não. Sem resposta, `fallback` diz o porquê."""

    model: str | None = None
    duration_ms: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    reply: str | None = None
    fallback: Fallback | None = None


def recommend(db: Session, request: PlayNextIn) -> RecommendationOut:
    games = library.list_games(db)
    excluded = set(request.exclude_ids)
    # Os sem fim estão sempre à mão; sugerir um deles só ajuda quem quer companhia.
    playable = PLAYABLE | {GameStatus.ENDLESS} if ranking.wants_company(request.mood) else PLAYABLE
    candidates = [game for game in games if game.status in playable and game.id not in excluded]
    if not candidates:
        raise NoCandidates

    history = _recent_feedback(db)
    session = ranking.Session(
        minutes=request.minutes,
        mood=request.mood,
        rejected_ids={item.game_id for item in history if item.accepted is False},
    )
    shortlist = ranking.rank(candidates, games, session)[:SHORTLIST_SIZE]
    choice, answer = _choose(shortlist, games, memory.list_memories(db), history, request)

    recommendation = Recommendation(
        game_id=choice.game.id,
        minutes=request.minutes,
        mood=request.mood,
        reason=choice.reason,
        source=choice.source,
        based_on={"games": choice.game_ids, "memories": choice.memory_ids},
        trace=_build_trace(shortlist, choice, answer).model_dump(mode="json"),
    )
    db.add(recommendation)
    db.commit()
    return _to_out(db, recommendation, choice.game)


def give_feedback(db: Session, recommendation_id: uuid.UUID, accepted: bool) -> RecommendationOut:
    recommendation = db.get(Recommendation, recommendation_id)
    if not recommendation:
        raise RecommendationNotFound
    recommendation.accepted = accepted
    db.commit()
    return _to_out(db, recommendation, library.get_game(db, recommendation.game_id))


def _choose(
    shortlist: list[Ranked],
    games: list[Game],
    memories: list[Memory],
    history: list[Recommendation],
    request: PlayNextIn,
) -> tuple[Choice, AiAnswer]:
    references = _references(games, exclude={item.game.id for item in shortlist})
    answer = _ask_ai(
        {
            "minutos": request.minutes,
            "humor": request.mood,
            "memorias": [{"id": item.id, "conteudo": item.content} for item in memories],
            "candidatos": [describe_game(item.game) for item in shortlist],
            "jogos_que_mostram_o_gosto": [describe_game(game) for game in references],
            "sugestoes_recentes": _describe_history(history, games),
        }
    )
    if answer.reply is not None:
        try:
            return _read_choice(answer.reply, shortlist, references, memories), answer
        except ValueError:  # inclui o ValidationError do Pydantic
            answer = replace(answer, fallback="invalid_reply")
    if answer.fallback != "not_configured":
        logger.warning("Recomendação por regras: %s", answer.fallback)
    return _choose_by_rules(shortlist[0]), answer


def _ask_ai(data: dict[str, Any]) -> AiAnswer:
    started = perf_counter()
    try:
        completion = llm.complete(
            [
                {"role": "system", "content": prompts.PLAY_NEXT},
                {"role": "user", "content": prompts.to_json(data)},
            ],
            json_mode=True,
            timeout=AI_TIMEOUT,
        )
    except llm.AiNotConfigured:
        return AiAnswer(fallback="not_configured")
    except llm.AiUnavailable:
        return AiAnswer(
            model=get_settings().ai_model,
            duration_ms=elapsed_ms(started),
            fallback="unavailable",
        )
    return AiAnswer(
        model=get_settings().ai_model,
        duration_ms=elapsed_ms(started),
        input_tokens=completion.input_tokens,
        output_tokens=completion.output_tokens,
        reply=completion.content,
    )


def _read_choice(
    reply: str, shortlist: list[Ranked], references: list[Game], memories: list[Memory]
) -> Choice:
    candidates = {str(item.game.id): item.game for item in shortlist}
    pick = _parse_pick(reply)
    if pick.game_id not in candidates or not pick.reason.strip():
        raise ValueError("escolha inválida")
    known_games = (candidates.keys() | {str(game.id) for game in references}) - {pick.game_id}
    return Choice(
        game=candidates[pick.game_id],
        reason=pick.reason.strip(),
        source="ai",
        game_ids=_known(pick.game_ids, known_games),
        memory_ids=_known(pick.memory_ids, {str(item.id) for item in memories}),
    )


def _choose_by_rules(best: Ranked) -> Choice:
    evidence = [game for factor in ranking.positive_factors(best)[:2] for game in factor.games]
    return Choice(
        game=best.game,
        reason=ranking.explain(best),
        source="rules",
        game_ids=[str(game.id) for game in evidence],
        memory_ids=[],
    )


def _build_trace(shortlist: list[Ranked], choice: Choice, answer: AiAnswer) -> RecommendationTrace:
    return RecommendationTrace(
        model=answer.model,
        duration_ms=answer.duration_ms,
        input_tokens=answer.input_tokens,
        output_tokens=answer.output_tokens,
        fallback=answer.fallback,
        reply=None if answer.reply is None else answer.reply[:TEXT_LIMIT],
        candidates=[
            CandidateTrace(
                game_id=item.game.id,
                title=item.game.title,
                score=round(item.score, 2),
                chosen=item.game.id == choice.game.id,
                factors=[
                    FactorTrace(
                        kind=factor.kind, label=factor.label, points=round(factor.points, 2)
                    )
                    for factor in item.factors
                ],
            )
            for item in shortlist
        ],
    )


def _parse_pick(text: str) -> AiPick:
    # Alguns modelos embrulham o JSON em ```json mesmo quando se pede só o objeto.
    return AiPick.model_validate_json(text[text.find("{") : text.rfind("}") + 1])


def _known(ids: list[str], allowed: set[str]) -> list[str]:
    return [item for item in dict.fromkeys(ids) if item in allowed]


def _references(games: list[Game], exclude: set[uuid.UUID]) -> list[Game]:
    """Jogos que mais dizem sobre o gosto: os mais amados e os mais rejeitados."""
    telling = [game for game in games if ranking.liking(game) and game.id not in exclude]
    return sorted(telling, key=lambda game: -abs(ranking.liking(game)))[:REFERENCE_SIZE]


def _recent_feedback(db: Session) -> list[Recommendation]:
    query = (
        select(Recommendation)
        .where(
            Recommendation.accepted.is_not(None),
            Recommendation.created_at >= now() - REJECTION_WINDOW,
        )
        .order_by(Recommendation.created_at.desc())
        .limit(HISTORY_SIZE)
    )
    return list(db.scalars(query))


def _describe_history(
    history: Sequence[Recommendation], games: Sequence[Game]
) -> list[dict[str, Any]]:
    titles = {game.id: game.title for game in games}
    return [
        {
            "titulo": titles[item.game_id],
            "resultado": "aceita" if item.accepted else "recusada",
            "humor": item.mood,
            "minutos": item.minutes,
        }
        for item in history
        if item.game_id in titles
    ]


def _to_out(db: Session, recommendation: Recommendation, game: Game) -> RecommendationOut:
    return RecommendationOut(
        id=recommendation.id,
        game=GameOut.model_validate(game),
        reason=recommendation.reason,
        source=recommendation.source,
        based_on=_resolve_based_on(db, recommendation.based_on),
        accepted=recommendation.accepted,
        trace=(
            RecommendationTrace.model_validate(recommendation.trace)
            if recommendation.trace
            else None
        ),
    )


def _resolve_based_on(db: Session, ids: dict[str, list[str]]) -> BasedOn:
    """Troca ids por conteúdo atual; o que foi apagado desde então some."""
    games = [db.get(Game, uuid.UUID(item)) for item in ids["games"]]
    memories = [db.get(Memory, uuid.UUID(item)) for item in ids["memories"]]
    return BasedOn(
        games=[GameRef(id=game.id, title=game.title) for game in games if game],
        memories=[MemoryRef(id=item.id, content=item.content) for item in memories if item],
    )
