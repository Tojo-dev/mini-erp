from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ServiceCreate(BaseModel):
    nom: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    prix_unitaire: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    unite: str = Field(default="heure", max_length=30)
    actif: bool = True


class ServiceRead(BaseModel):
    id: int
    reference: str
    nom: str
    description: str | None
    prix_unitaire: Decimal
    unite: str
    actif: bool
    cree_le: datetime

    model_config = ConfigDict(from_attributes=True)
