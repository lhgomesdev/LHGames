import uuid

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.library.schemas import GameCreate, GameUpdate, LibraryStats
from app.models import Game, GameStatus, now


class GameNotFound(Exception):
    pass


class DuplicateGame(Exception):
    pass


def list_games(db: Session, status: GameStatus | None = None, q: str | None = None) -> list[Game]:
    query = select(Game).order_by(Game.updated_at.desc())
    if status:
        query = query.where(Game.status == status)
    if q:
        query = query.where(Game.title.icontains(q, autoescape=True))
    return list(db.scalars(query))


def get_game(db: Session, game_id: uuid.UUID) -> Game:
    game = db.get(Game, game_id)
    if not game:
        raise GameNotFound
    return game


def add_game(db: Session, data: GameCreate, *, commit: bool = True) -> Game:
    game = Game(**data.model_dump())
    _stamp_dates(game)
    db.add(game)
    _save(db, commit)
    return game


def update_game(db: Session, game_id: uuid.UUID, data: GameUpdate, *, commit: bool = True) -> Game:
    game = get_game(db, game_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(game, field, value)
    _stamp_dates(game)
    _save(db, commit)
    return game


def delete_game(db: Session, game_id: uuid.UUID) -> None:
    db.delete(get_game(db, game_id))
    db.commit()


def get_stats(db: Session) -> LibraryStats:
    counts = dict(db.execute(select(Game.status, func.count()).group_by(Game.status)).all())
    hours, average = db.execute(select(func.sum(Game.hours_played), func.avg(Game.rating))).one()
    backlog = db.scalar(
        select(func.sum(Game.hours_to_beat)).where(Game.status == GameStatus.BACKLOG)
    )
    return LibraryStats(
        total=sum(counts.values()),
        by_status={status: counts.get(status, 0) for status in GameStatus},
        hours_played=hours or 0,
        backlog_hours=backlog or 0,
        average_rating=round(float(average), 1) if average is not None else None,
    )


def _stamp_dates(game: Game) -> None:
    if game.status == GameStatus.PLAYING and not game.started_at:
        game.started_at = now()
    if game.status == GameStatus.FINISHED:
        game.finished_at = game.finished_at or now()
    else:
        game.finished_at = None


def _save(db: Session, commit: bool) -> None:
    try:
        db.commit() if commit else db.flush()
    except IntegrityError as error:
        db.rollback()
        raise DuplicateGame from error
