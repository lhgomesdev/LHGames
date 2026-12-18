"""Preenche uma biblioteca vazia com dados de exemplo: uv run python seed.py"""

from typing import NamedTuple

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.catalog import sample
from app.config import get_settings
from app.db import SessionLocal
from app.library import service as library
from app.library.schemas import GameCreate
from app.models import Game, GameStatus, Memory


class Entry(NamedTuple):
    igdb_id: int
    status: GameStatus
    platform: str = sample.PC
    hours_played: float = 0
    rating: int | None = None
    notes: str = ""


ENTRIES = [
    Entry(-2, GameStatus.FINISHED, sample.SWITCH, 62, 10, "Perfeito para partidas curtas."),
    Entry(-9, GameStatus.FINISHED, hours_played=24, rating=10, notes="Descobrir tudo sozinho."),
    Entry(-7, GameStatus.FINISHED, hours_played=11, rating=9, notes="Humor e puzzles no ponto."),
    Entry(-11, GameStatus.FINISHED, sample.PS4, 35, 9, "A relação dos dois carrega o jogo."),
    Entry(-20, GameStatus.FINISHED, hours_played=4, rating=8, notes="Curto e marcante."),
    Entry(
        -29,
        GameStatus.DROPPED,
        hours_played=22,
        rating=4,
        notes="Mapa grande demais, tudo muito repetitivo.",
    ),
    Entry(
        -17,
        GameStatus.DROPPED,
        hours_played=9,
        rating=6,
        notes="Combate ótimo, mas cansei de repetir chefe depois do trabalho.",
    ),
    Entry(-15, GameStatus.PLAYING, hours_played=38, notes="Ato 2, só no fim de semana."),
    Entry(-18, GameStatus.PLAYING, sample.SWITCH, 17, 9, "Uma partida antes de dormir."),
    Entry(-10, GameStatus.PAUSED, sample.PS4, 26, notes="Bonito, mas parei no capítulo 3."),
    Entry(-8, GameStatus.BACKLOG),
    Entry(-4, GameStatus.BACKLOG, sample.SWITCH),
    Entry(-3, GameStatus.BACKLOG, sample.SWITCH),
    Entry(-30, GameStatus.BACKLOG),
    Entry(-22, GameStatus.BACKLOG),
    Entry(-1, GameStatus.BACKLOG, hours_played=3, notes="Só fiz o começo."),
    Entry(-5, GameStatus.WISHLIST, sample.PS5),
    Entry(-13, GameStatus.WISHLIST, sample.SWITCH),
]

MEMORIES = [
    "Durante a semana joga pouco, em sessões de até uma hora.",
    "Prefere histórias fortes e mundos compactos a mapas enormes cheios de tarefas repetidas.",
    "Não gosta de jogos que exigem repetir o mesmo chefe muitas vezes.",
]


def seed(db: Session) -> None:
    if get_settings().env == "production":
        raise SystemExit("O seed não roda em produção.")
    if db.scalar(select(func.count()).select_from(Game)):
        raise SystemExit("A biblioteca já tem jogos; nada foi alterado.")

    for entry in ENTRIES:
        library.add_game(db, _to_game(entry), commit=False)
    db.add_all(Memory(content=content) for content in MEMORIES)
    db.commit()
    print(f"{len(ENTRIES)} jogos e {len(MEMORIES)} memórias adicionados.")


def _to_game(entry: Entry) -> GameCreate:
    game = sample.get(entry.igdb_id)
    if not game:
        raise ValueError(f"Jogo {entry.igdb_id} não existe na lista de exemplo")
    return GameCreate(
        **game.model_dump(exclude={"platforms"}),
        platform=entry.platform,
        status=entry.status,
        hours_played=entry.hours_played,
        rating=entry.rating,
        notes=entry.notes,
    )


if __name__ == "__main__":
    with SessionLocal() as session:
        seed(session)
