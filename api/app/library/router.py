import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.library import service
from app.library.schemas import GameCreate, GameOut, GameUpdate, LibraryStats
from app.models import Game, GameStatus

router = APIRouter(prefix="/games", tags=["library"])
Db = Annotated[Session, Depends(get_db)]

NOT_FOUND = "Esse jogo não está na sua biblioteca."
DUPLICATE = "Esse jogo já está na sua biblioteca nessa plataforma."


@router.get("", response_model=list[GameOut])
def list_games(db: Db, status: GameStatus | None = None, q: str | None = None) -> list[Game]:
    return service.list_games(db, status, q)


@router.post("", response_model=GameOut, status_code=status.HTTP_201_CREATED)
def add_game(data: GameCreate, db: Db) -> Game:
    try:
        return service.add_game(db, data)
    except service.DuplicateGame as error:
        raise HTTPException(status.HTTP_409_CONFLICT, DUPLICATE) from error


# Antes de /{game_id}, senão "stats" seria lido como id.
@router.get("/stats")
def get_stats(db: Db) -> LibraryStats:
    return service.get_stats(db)


@router.get("/{game_id}", response_model=GameOut)
def get_game(game_id: uuid.UUID, db: Db) -> Game:
    try:
        return service.get_game(db, game_id)
    except service.GameNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND) from error


@router.patch("/{game_id}", response_model=GameOut)
def update_game(game_id: uuid.UUID, data: GameUpdate, db: Db) -> Game:
    try:
        return service.update_game(db, game_id, data)
    except service.GameNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND) from error
    except service.DuplicateGame as error:
        raise HTTPException(status.HTTP_409_CONFLICT, DUPLICATE) from error


@router.delete("/{game_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_game(game_id: uuid.UUID, db: Db) -> None:
    try:
        service.delete_game(db, game_id)
    except service.GameNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND) from error
