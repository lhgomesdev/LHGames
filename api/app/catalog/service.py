from sqlalchemy.orm import Session

from app.catalog.schemas import CatalogGame


class CatalogUnavailable(Exception):
    pass


def search(db: Session, query: str, limit: int = 8) -> list[CatalogGame]:
    raise NotImplementedError


def get(db: Session, igdb_id: int) -> CatalogGame | None:
    raise NotImplementedError
