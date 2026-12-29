import uuid
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.library import service as library
from app.models import Purchase, PurchaseKind, SpendingLimit
from app.spending.schemas import PurchaseData

# O servidor roda em UTC, que à noite já está no dia seguinte.
BRASILIA = timezone(timedelta(hours=-3))


class PurchaseNotFound(Exception):
    pass


def today() -> date:
    return datetime.now(BRASILIA).date()


def list_purchases(db: Session) -> list[Purchase]:
    return list(db.scalars(select(Purchase).order_by(Purchase.created_at.desc())))


def add_purchase(db: Session, data: PurchaseData, *, commit: bool = True) -> Purchase:
    _check_game(db, data)
    purchase = Purchase(**data.model_dump())
    db.add(purchase)
    db.commit() if commit else db.flush()
    return purchase


def replace_purchase(db: Session, purchase_id: uuid.UUID, data: PurchaseData) -> Purchase:
    purchase = _get_purchase(db, purchase_id)
    _check_game(db, data)
    for field, value in data.model_dump().items():
        setattr(purchase, field, value)
    db.commit()
    return purchase


def delete_purchase(db: Session, purchase_id: uuid.UUID) -> None:
    db.delete(_get_purchase(db, purchase_id))
    db.commit()


def find_price(db: Session, game_id: uuid.UUID) -> Purchase | None:
    """A compra do jogo em si. DLC e outros extras não contam."""
    return db.scalar(
        select(Purchase)
        .where(Purchase.game_id == game_id, Purchase.kind == PurchaseKind.GAME)
        .limit(1)
    )


def get_monthly_limit(db: Session) -> int | None:
    limit = db.get(SpendingLimit, 1)
    return limit.monthly_cents if limit else None


def set_monthly_limit(db: Session, cents: int | None) -> None:
    """Sem valor, remove o limite."""
    if cents is not None:
        db.merge(SpendingLimit(id=1, monthly_cents=cents))
    elif limit := db.get(SpendingLimit, 1):
        db.delete(limit)
    db.commit()


def _get_purchase(db: Session, purchase_id: uuid.UUID) -> Purchase:
    purchase = db.get(Purchase, purchase_id)
    if not purchase:
        raise PurchaseNotFound
    return purchase


def _check_game(db: Session, data: PurchaseData) -> None:
    if data.game_id:
        library.get_game(db, data.game_id)
