
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.facture import Facture, Paiement
from app.schemas.paiement import PaiementCreate


def enregistrer_paiement(
    db: Session,
    facture_id: int,
    donnees: PaiementCreate,
) -> Paiement:
    """Enregistre un paiement et actualise le statut de la facture."""

    try:
        # 1. Récupérer la facture et verrouiller sa ligne en base.
        facture = db.scalar(
            select(Facture)
            .options(selectinload(Facture.paiements))
            .where(Facture.id == facture_id)
            .with_for_update()
        )

        if facture is None:
            raise ValueError(
                f"La facture ID {facture_id} n'existe pas."
            )

        # 2. Vérifier le statut de la facture.
        if facture.statut == "BROUILLON":
            raise ValueError(
                "Impossible d'enregistrer un paiement sur une facture brouillon."
            )

        if facture.statut == "ANNULEE":
            raise ValueError(
                "Impossible de payer une facture annulée."
            )

        if facture.statut == "PAYEE":
            raise ValueError(
                "Cette facture est déjà entièrement payée."
            )

        if facture.statut not in (
            "EMISE",
            "PARTIELLEMENT_PAYEE",
        ):
            raise ValueError(
                "Le statut de la facture ne permet pas un paiement."
            )

        # 3. Calculer le solde avant le nouveau paiement.
        total_paye = sum(
            (
                paiement.montant
                for paiement in facture.paiements
            ),
            Decimal("0.00"),
        )

        solde_restant = facture.total_ttc - total_paye

        if donnees.montant > solde_restant:
            raise ValueError(
                "Le paiement dépasse le solde restant à payer."
            )

        # 4. Créer le paiement.
        paiement = Paiement(
            facture_id=facture.id,
            date_paiement=donnees.date_paiement,
            montant=donnees.montant,
            mode_paiement=donnees.mode_paiement,
            reference_paiement=donnees.reference_paiement,
            notes=donnees.notes,
        )

        db.add(paiement)
        db.flush()

        # 5. Actualiser le statut de la facture.
        nouveau_total_paye = total_paye + paiement.montant

        if nouveau_total_paye == facture.total_ttc:
            facture.statut = "PAYEE"
        else:
            facture.statut = "PARTIELLEMENT_PAYEE"

        db.commit()

        # 6. Retourner le paiement enregistré.
        db.refresh(paiement)

        return paiement

    except Exception:
        db.rollback()
        raise
