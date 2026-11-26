from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ClientCreate(BaseModel):
    nom: str = Field(min_length=1, max_length=150)
    email: str | None = Field(default=None, max_length=255)
    telephone: str | None = Field(default=None, max_length=30)
    adresse: str | None = Field(default=None, max_length=255)
    plafond_credit: Decimal = Field(
        default=Decimal("0.00"), ge=0, max_digits=14, decimal_places=2
    )


class ClientRead(BaseModel):
    id: int
    nom: str
    email: str | None
    telephone: str | None
    adresse: str | None
    plafond_credit: Decimal
    actif: bool
    cree_le: datetime

    model_config = ConfigDict(from_attributes=True)
