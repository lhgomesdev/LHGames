import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.library.router import NOT_FOUND as GAME_NOT_FOUND
from app.library.service import GameNotFound
from app.models import Purchase
from app.spending import service
from app.spending.schemas import MonthlyLimit, PurchaseData, PurchaseOut, Spending

router = APIRouter(prefix="/spending", tags=["spending"])
Db = Annotated[Session, Depends(get_db)]

NOT_FOUND = "Esse gasto não existe mais."


@router.get("")
def get_spending(db: Db) -> Spending:
    return Spending(
        monthly_limit_cents=service.get_monthly_limit(db),
        purchases=[PurchaseOut.model_validate(item) for item in service.list_purchases(db)],
    )


@router.post("/purchases", response_model=PurchaseOut, status_code=status.HTTP_201_CREATED)
def add_purchase(data: PurchaseData, db: Db) -> Purchase:
    try:
        return service.add_purchase(db, data)
    except GameNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, GAME_NOT_FOUND) from error


@router.put("/purchases/{purchase_id}", response_model=PurchaseOut)
def replace_purchase(purchase_id: uuid.UUID, data: PurchaseData, db: Db) -> Purchase:
    try:
        return service.replace_purchase(db, purchase_id, data)
    except service.PurchaseNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND) from error
    except GameNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, GAME_NOT_FOUND) from error


@router.delete("/purchases/{purchase_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_purchase(purchase_id: uuid.UUID, db: Db) -> None:
    try:
        service.delete_purchase(db, purchase_id)
    except service.PurchaseNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND) from error


@router.put("/limit")
def set_monthly_limit(data: MonthlyLimit, db: Db) -> MonthlyLimit:
    service.set_monthly_limit(db, data.monthly_limit_cents)
    return data
