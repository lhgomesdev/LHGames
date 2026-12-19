from collections.abc import Iterator
from contextlib import contextmanager
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.catalog.service import CatalogUnavailable
from app.db import get_db
from app.steam import service
from app.steam.client import PrivateProfile, SteamAccessDenied, SteamUnavailable
from app.steam.schemas import SteamGame, SteamImport, SteamImportResult, SteamSyncResult

router = APIRouter(prefix="/steam", tags=["steam"])
Db = Annotated[Session, Depends(get_db)]

ERRORS: dict[type[Exception], tuple[int, str]] = {
    service.SteamNotConfigured: (
        status.HTTP_503_SERVICE_UNAVAILABLE,
        "A importação da Steam não está configurada no servidor.",
    ),
    SteamUnavailable: (
        status.HTTP_502_BAD_GATEWAY,
        "A Steam não respondeu. Tente de novo em instantes.",
    ),
    SteamAccessDenied: (
        status.HTTP_502_BAD_GATEWAY,
        "A Steam recusou o acesso. Confira a chave e o SteamID configurados no servidor.",
    ),
    PrivateProfile: (
        status.HTTP_502_BAD_GATEWAY,
        "A Steam não mostrou seus jogos. Confira se a chave e o SteamID configurados no servidor "
        "são da mesma conta. Se não forem, deixe “Detalhes dos jogos” público no perfil.",
    ),
    CatalogUnavailable: (
        status.HTTP_502_BAD_GATEWAY,
        "O catálogo de jogos não respondeu e nada foi importado. Tente de novo em instantes.",
    ),
    service.LibraryChanged: (
        status.HTTP_409_CONFLICT,
        "A biblioteca mudou durante a importação e nada foi importado. Tente de novo.",
    ),
}


@contextmanager
def _http_errors() -> Iterator[None]:
    try:
        yield
    except tuple(ERRORS) as error:
        code, detail = ERRORS[type(error)]
        raise HTTPException(code, detail) from error


@router.get("/games")
def list_games(db: Db) -> list[SteamGame]:
    with _http_errors():
        return service.list_games(db)


@router.post("/import")
def import_games(data: SteamImport, db: Db) -> SteamImportResult:
    with _http_errors():
        return service.import_games(db, data.games)


@router.post("/sync")
def sync(db: Db) -> SteamSyncResult:
    with _http_errors():
        return service.sync(db)
