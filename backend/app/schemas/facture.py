from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.paiement import PaiementRead


TypeFacture = Literal[
    "ACOMPTE",
    "INTERMEDIAIRE",
    "SOLDE",
]

StatutFacture = Literal[
    "BROUILLON",
    "EMISE",
    "PARTIELLEMENT_PAYEE",
    "PAYEE",
    "ANNULEE",
]


ModeAcompte = Literal[
    "POURCENTAGE",
    "MONTANT",
]


class LigneFactureCreate(BaseModel):
    ligne_devis_id: int | None = Field(
        default=None,
        gt=0,
    )

    designation: str = Field(
        min_length=1,
        max_length=150,
    )

    unite: str = Field(
        min_length=1,
        max_length=30,
    )

    quantite: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=3,
    )

    prix_unitaire: Decimal = Field(
        ge=0,
        max_digits=14,
        decimal_places=2,
    )

    taux_tva: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        le=100,
        max_digits=5,
        decimal_places=2,
    )


class FactureCreate(BaseModel):
    devis_id: int = Field(gt=0)

    type: TypeFacture

    date_echeance: date | None = None

    taux_tva: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        le=100,
        max_digits=5,
        decimal_places=2,
    )

    mode_acompte: ModeAcompte | None = None

    valeur_acompte: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=14,
        decimal_places=2,
    )

    lignes: list[LigneFactureCreate] = Field(
        default_factory=list,
    )

    notes: str | None = None


    @model_validator(mode="after")
    def verifier_acompte(self):

        if self.type == "ACOMPTE":

            if self.mode_acompte is None:
                raise ValueError(
                    "Une facture d'acompte doit définir un mode de calcul."
                )

            if self.valeur_acompte is None:
                raise ValueError(
                    "Une facture d'acompte doit définir une valeur."
                )

        return self


class LigneFactureRead(BaseModel):
    id: int
    ligne_devis_id: int | None
    designation: str
    unite: str
    quantite: Decimal
    prix_unitaire: Decimal
    taux_tva: Decimal
    montant_ht: Decimal

    model_config = ConfigDict(
        from_attributes=True
    )


class FactureRead(BaseModel):
    id: int
    numero: str

    devis_id: int
    client_id: int

    type: TypeFacture
    statut: StatutFacture

    date_facture: date
    date_echeance: date | None

    taux_tva: Decimal

    total_ht: Decimal
    montant_tva: Decimal
    total_ttc: Decimal

    mode_acompte: str | None
    valeur_acompte: Decimal | None

    notes: str | None

    cree_le: datetime
    emise_le: datetime | None

    lignes: list[LigneFactureRead]

    paiements: list[PaiementRead]

    solde_du: Decimal

    model_config = ConfigDict(
        from_attributes=True
    )
