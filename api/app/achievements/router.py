import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.achievements import service
from app.achievements.schemas import Achievement
from app.db import get_db
from app.library import service as library
from app.library.router import NOT_FOUND
from app.steam import service as steam
from app.steam.router import ERRORS

router = APIRouter(prefix="/games", tags=["achievements"])

NO_ACHIEVEMENTS = "Esse jogo não tem conquistas na Steam ou não está vinculado a ela."


@router.get("/{game_id}/achievements")
def list_achievements(
    game_id: uuid.UUID, db: Annotated[Session, Depends(get_db)]
) -> list[Achievement]:
    try:
        game = library.get_game(db, game_id)
        client = steam.steam_client()
        if not client:
            raise steam.SteamNotConfigured
        return service.list_achievements(client, game)
    except library.GameNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND) from error
    except service.NoAchievements as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NO_ACHIEVEMENTS) from error
    except tuple(ERRORS) as error:
        code, detail = ERRORS[type(error)]
        raise HTTPException(code, detail) from error
