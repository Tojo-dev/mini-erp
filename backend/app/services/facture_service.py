from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, selectinload

from app.models.client import Client
from app.models.devis import Devis
from app.models.facture import Facture, LigneFacture, Paiement
from app.schemas.facture import FactureCreate


def generer_numero_facture(db: Session) -> str:
    """Génère un numéro de facture unique pour l'année en cours."""

    annee = date.today().year
    prefixe = f"FAC-{annee}-"

    # Verrouille la génération des numéros pour l'année en cours.
    cle_verrou = 9_100_000_000 + annee

    db.execute(
        text("SELECT pg_advisory_xact_lock(:cle_verrou)"),
        {"cle_verrou": cle_verrou},
    )

    dernier_numero = db.scalar(
        select(func.max(Facture.numero)).where(
            Facture.numero.like(f"{prefixe}%")
        )
    )

    if dernier_numero is None:
        sequence = 1
    else:
        sequence = int(dernier_numero.rsplit("-", 1)[1]) + 1

    return f"{prefixe}{sequence:05d}"


def calculer_solde_du(facture: Facture) -> Decimal:
    """Calcule le solde restant à payer d'une facture."""

    total_paye = sum(
        (
            paiement.montant
            for paiement in facture.paiements
        ),
        Decimal("0.00"),
    )

    solde = facture.total_ttc - total_paye

    return solde.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


def calculer_montants(
    total_ht: Decimal,
    taux_tva: Decimal,
) -> tuple[Decimal, Decimal, Decimal]:
    """Calcule le HT, la TVA et le TTC avec un arrondi à deux décimales."""

    total_ht = total_ht.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )

    montant_tva = (
        total_ht * taux_tva / Decimal("100")
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )

    total_ttc = total_ht + montant_tva

    return total_ht, montant_tva, total_ttc


def creer_facture_acompte(
    db: Session,
    donnees: FactureCreate,
) -> Facture:
    """Crée une facture d'acompte à partir d'un devis accepté."""

    try:
        devis = db.scalar(
            select(Devis)
            .options(selectinload(Devis.lignes))
            .where(Devis.id == donnees.devis_id)
            .with_for_update()
        )

        if devis is None:
            raise ValueError(
                f"Le devis ID {donnees.devis_id} n'existe pas."
            )

        if devis.statut != "ACCEPTE":
            raise ValueError(
                "Seul un devis accepté peut être facturé."
            )

        if donnees.type != "ACOMPTE":
            raise ValueError(
                "Cette fonction est réservée aux factures d'acompte."
            )

        total_devis_ht = devis.total_ht

        if total_devis_ht <= Decimal("0.00"):
            raise ValueError(
                "Le devis doit avoir un total HT positif."
            )

        if donnees.mode_acompte == "POURCENTAGE":
            if donnees.valeur_acompte > Decimal("100"):
                raise ValueError(
                    "Le pourcentage d'acompte ne peut pas dépasser 100 %."
                )

            montant_ht = (
                total_devis_ht * donnees.valeur_acompte
                / Decimal("100")
            ).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )

        elif donnees.mode_acompte == "MONTANT":
            montant_ht = donnees.valeur_acompte.quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )

        else:
            raise ValueError(
                "Mode d'acompte invalide."
            )

        montant_deja_facture = db.scalar(
            select(
                func.coalesce(
                    func.sum(Facture.total_ht),
                    0,
                )
            ).where(
                Facture.devis_id == devis.id,
                Facture.statut != "ANNULEE",
            )
        )

        montant_deja_facture = Decimal(
            str(montant_deja_facture)
        )

        montant_restant = total_devis_ht - montant_deja_facture

        if montant_ht <= Decimal("0.00"):
            raise ValueError(
                "Le montant de l'acompte doit être positif."
            )

        if montant_ht > montant_restant:
            raise ValueError(
                "L'acompte dépasse le montant HT restant à facturer."
            )

        total_ht, montant_tva, total_ttc = calculer_montants(
            montant_ht,
            donnees.taux_tva,
        )

        facture = Facture(
            numero=generer_numero_facture(db),
            devis_id=devis.id,
            client_id=devis.client_id,
            type="ACOMPTE",
            statut="BROUILLON",
            date_facture=date.today(),
            date_echeance=donnees.date_echeance,
            taux_tva=donnees.taux_tva,
            total_ht=total_ht,
            montant_tva=montant_tva,
            total_ttc=total_ttc,
            mode_acompte=donnees.mode_acompte,
            valeur_acompte=donnees.valeur_acompte,
            notes=donnees.notes,
        )

        db.add(facture)
        db.flush()

        ligne = LigneFacture(
            facture_id=facture.id,
            ligne_devis_id=None,
            designation=f"Acompte sur devis {devis.numero}",
            unite="FORFAIT",
            quantite=Decimal("1.000"),
            prix_unitaire=total_ht,
            taux_tva=donnees.taux_tva,
            montant_ht=total_ht,
        )

        db.add(ligne)
        db.commit()

        return obtenir_facture_par_id(db, facture.id)

    except Exception:
        db.rollback()
        raise


def obtenir_facture_par_id(
    db: Session,
    facture_id: int,
) -> Facture | None:
    """Récupère une facture avec ses lignes et ses paiements."""

    requete = (
        select(Facture)
        .options(
            selectinload(Facture.lignes),
            selectinload(Facture.paiements),
        )
        .where(Facture.id == facture_id)
    )

    return db.scalar(requete)


def emettre_facture(
    db: Session,
    facture_id: int,
) -> Facture:
    """Émet une facture brouillon."""

    try:
        facture = db.scalar(
            select(Facture)
            .options(selectinload(Facture.lignes))
            .where(Facture.id == facture_id)
            .with_for_update()
        )

        if facture is None:
            raise ValueError(
                f"La facture ID {facture_id} n'existe pas."
            )

        if facture.statut != "BROUILLON":
            raise ValueError(
                "Seule une facture brouillon peut être émise."
            )

        if not facture.lignes:
            raise ValueError(
                "Impossible d'émettre une facture sans ligne."
            )

        if facture.total_ttc <= Decimal("0.00"):
            raise ValueError(
                "Le montant TTC doit être positif pour émettre la facture."
            )

        facture.statut = "EMISE"
        facture.emise_le = datetime.now(timezone.utc)

        db.commit()

        facture_emise = obtenir_facture_par_id(
            db,
            facture.id,
        )

        if facture_emise is None:
            raise RuntimeError(
                "La facture émise est introuvable."
            )

        return facture_emise

    except Exception:
        db.rollback()
        raise


def lister_factures(db: Session) -> list[Facture]:
    """Retourne toutes les factures avec leurs lignes et paiements."""
    return db.scalars(
        select(Facture)
        .options(
            selectinload(Facture.lignes),
            selectinload(Facture.paiements),
        )
        .order_by(Facture.id.desc())
    ).all()
