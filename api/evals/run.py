"""Avalia a IA configurada no .env: `uv run python -m evals.run`.

Usa banco em memória e o catálogo de exemplo. Sem chave de IA, roda só as regras do play-next.
"""

import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager

# Antes de importar o app: a avaliação não toca no banco real nem na IGDB.
os.environ.update(DATABASE_URL="sqlite://", IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET="")

from sqlalchemy.orm import Session

from app.agent import chat, llm, play_next
from app.config import get_settings
from app.db import Base, build_engine
from app.library import service as library
from app.library.schemas import GameCreate
from app.memory import service as memory
from app.models import Recommendation
from evals.scenarios import (
    CHAT_CASES,
    LIBRARY,
    PLAY_NEXT_CASES,
    ChatCase,
    PlayNextCase,
    check_chat,
    check_play_next,
)

THRESHOLD = 0.85


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    with_ai = get_settings().ai_enabled
    if with_ai:
        print(f"Modelo: {get_settings().ai_model}\n")
    else:
        print("Sem AI_MODEL/AI_API_KEY: só as regras do play-next. A IA NÃO foi avaliada.\n")

    results = [
        _report(f"play-next: {case.name}", run_play_next(case, with_ai))
        for case in PLAY_NEXT_CASES
        if with_ai or not case.needs_ai
    ]
    if with_ai:
        results += [_report(f"chat: {case.name}", run_chat(case)) for case in CHAT_CASES]

    rate = sum(results) / len(results)
    print(f"\n{sum(results)}/{len(results)} cenários ({rate:.0%}), mínimo {THRESHOLD:.0%}")
    return 0 if rate >= THRESHOLD else 1


def run_play_next(case: PlayNextCase, with_ai: bool) -> dict[str, bool]:
    with _database(case.library, case.memories) as db:
        if case.rejected:
            [game] = library.list_games(db, q=case.rejected)
            db.add(
                Recommendation(
                    game_id=game.id, reason="", source="rules", based_on={}, accepted=False
                )
            )
            db.commit()
        return check_play_next(case, play_next.recommend(db, case.request), with_ai)


def run_chat(case: ChatCase) -> dict[str, bool]:
    with _database(LIBRARY, []) as db:
        try:
            answers = [chat.send(db, message) for message in case.messages]
        except llm.AiUnavailable:
            return {"IA respondeu": False}
        # O cartão pode sair em qualquer resposta da conversa.
        proposals = [proposal for answer in answers for proposal in answer.proposals]
        return check_chat(case, answers[-1].model_copy(update={"proposals": proposals}))


@contextmanager
def _database(games: list[GameCreate], memories: list[str]) -> Iterator[Session]:
    engine = build_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as db:
        for game in games:
            library.add_game(db, game)
        for content in memories:
            memory.add_memory(db, content)
        yield db
    engine.dispose()


def _report(name: str, checks: dict[str, bool]) -> bool:
    failed = [check for check, passed in checks.items() if not passed]
    print(f"{'FALHOU' if failed else 'ok':<7} {name:<45} {', '.join(failed)}")
    return not failed


if __name__ == "__main__":
    sys.exit(main())
