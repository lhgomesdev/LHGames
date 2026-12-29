import uuid
from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.models import PurchaseKind

MAX_CENTS = 100_000_000  # R$ 1 milhão: acima disso é erro de digitação
OLDEST_DATE = date(1970, 1, 1)

Name = StringConstraints(strip_whitespace=True, min_length=1, max_length=80)


class PurchaseDetails(BaseModel):
    """O gasto sem dizer de qual jogo é."""

    amount_cents: int = Field(ge=0, le=MAX_CENTS)
    kind: PurchaseKind = PurchaseKind.GAME
    store: Annotated[str, Name] | None = None
    purchased_on: date | None = Field(default=None, ge=OLDEST_DATE)
    note: str = Field(default="", max_length=300)


class PurchaseData(PurchaseDetails):
    """Criar e editar enviam a compra inteira."""

    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    game_id: uuid.UUID | None = None
    platform: Annotated[str, Name] | None = None

    @model_validator(mode="after")
    def subscription_has_no_game(self) -> "PurchaseData":
        if self.kind == PurchaseKind.SUBSCRIPTION and self.game_id:
            raise ValueError("assinatura não pertence a um jogo")
        return self


class PurchaseOut(PurchaseData):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class MonthlyLimit(BaseModel):
    monthly_limit_cents: int | None = Field(gt=0, le=MAX_CENTS)


class Spending(MonthlyLimit):
    purchases: list[PurchaseOut]
