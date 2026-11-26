
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


StatutDevis = Literal["BROUILLON", "ENVOYE", "ACCEPTE", "REFUSE"]


class LigneDevisCreate(BaseModel):
    produit_id: int | None = Field(default=None, gt=0)
    service_id: int | None = Field(default=None, gt=0)
    quantite: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=3,
    )

    @model_validator(mode="after")
    def verifier_type_ligne(self):
        if (self.produit_id is None) == (self.service_id is None):
            raise ValueError(
                "Une ligne doit contenir un produit ou un service, "
                "mais pas les deux."
            )
        return self


class DevisCreate(BaseModel):
    client_id: int = Field(gt=0)
    date_validite: date | None = None
    notes: str | None = Field(default=None, max_length=1000)
    lignes: list[LigneDevisCreate] = Field(min_length=1)


class LigneDevisRead(BaseModel):
    id: int
    produit_id: int | None
    service_id: int | None
    reference_produit: str | None
    reference_service: str | None
    designation: str
    unite: str
    quantite: Decimal
    prix_unitaire: Decimal

    model_config = ConfigDict(from_attributes=True)


class DevisRead(BaseModel):
    id: int
    numero: str
    client_id: int
    date_devis: date
    date_validite: date | None
    statut: StatutDevis
    notes: str | None
    cree_le: datetime
    lignes: list[LigneDevisRead]
    total_ht: Decimal

    model_config = ConfigDict(from_attributes=True)


class DevisUpdate(BaseModel):
    date_validite: date | None = None
    notes: str | None = Field(default=None, max_length=1000)
    lignes: list[LigneDevisCreate] | None = Field(
        default=None,
        min_length=1,
    )


class DevisStatutUpdate(BaseModel):
    statut: StatutDevis
