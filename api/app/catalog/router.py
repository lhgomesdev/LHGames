from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.catalog import service
from app.catalog.schemas import CatalogGame
from app.db import get_db

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("/search")
def search(
    db: Annotated[Session, Depends(get_db)],
    q: Annotated[str, Query(max_length=100)] = "",
) -> list[CatalogGame]:
    try:
        return service.search(db, q)
    except service.CatalogUnavailable as error:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            "O catálogo de jogos não respondeu. Tente de novo em instantes.",
        ) from error
