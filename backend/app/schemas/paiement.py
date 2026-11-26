from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PaiementCreate(BaseModel):
    date_paiement: date = Field(default_factory=date.today)
    montant: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    mode_paiement: str = Field(min_length=1, max_length=30)
    reference_paiement: str | None = Field(default=None, max_length=100)
    notes: str | None = None


class PaiementRead(BaseModel):
    id: int
    facture_id: int
    date_paiement: date
    montant: Decimal
    mode_paiement: str
    reference_paiement: str | None
    notes: str | None
    cree_le: datetime

    model_config = ConfigDict(from_attributes=True)
