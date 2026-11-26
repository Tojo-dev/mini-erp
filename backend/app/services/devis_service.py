
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.client import Client
from app.models.produit import Produit
from app.models.service import Service
from app.models.devis import Devis, LigneDevis
from app.schemas.devis import DevisCreate


def preparer_ligne_devis(
    db: Session,
    donnees,
) -> LigneDevis:
    """Prépare une ligne à partir du catalogue."""

    if donnees.produit_id is not None:
        article = db.get(Produit, donnees.produit_id)

        if article is None:
            raise ValueError(
                f"Le produit ID {donnees.produit_id} n'existe pas."
            )

        if not article.actif:
            raise ValueError(
                f"Le produit {article.reference} est inactif."
            )

        return LigneDevis(
            produit_id=article.id,
            service_id=None,
            reference_produit=article.reference,
            reference_service=None,
            designation=article.nom,
            unite=article.unite,
            quantite=donnees.quantite,
            prix_unitaire=article.prix_unitaire,
        )

    prestation = db.get(Service, donnees.service_id)

    if prestation is None:
        raise ValueError(
            f"Le service ID {donnees.service_id} n'existe pas."
        )

    if not prestation.actif:
        raise ValueError(
            f"Le service {prestation.reference} est inactif."
        )

    return LigneDevis(
        produit_id=None,
        service_id=prestation.id,
        reference_produit=None,
        reference_service=prestation.reference,
        designation=prestation.nom,
        unite=prestation.unite,
        quantite=donnees.quantite,
        prix_unitaire=prestation.prix_unitaire,
    )



def generer_numero_devis(db: Session) -> str:
    """Génère un numéro de devis unique pour l'année en cours."""
    annee = date.today().year
    prefixe = f"DEV-{annee}-"

    # Verrouille la génération des numéros pour cette année.
    # Le verrou reste actif jusqu'au commit ou rollback.
    cle_verrou = 9_000_000_000 + annee

    db.execute(
        text("SELECT pg_advisory_xact_lock(:cle_verrou)"),
        {"cle_verrou": cle_verrou},
    )
    # Recherche le dernier numéro après avoir obtenu le verrou.
    dernier_numero = db.scalar(
        select(func.max(Devis.numero)).where(
            Devis.numero.like(f"{prefixe}%")
        )
    )
    if dernier_numero is None:
        sequence = 1
    else:
        sequence = int(dernier_numero.rsplit("-", 1)[1]) + 1

    return f"{prefixe}{sequence:05d}"



def creer_devis(db: Session, donnees: DevisCreate) -> Devis:
    """Crée un devis et toutes ses lignes dans une transaction."""

    try:
        client = db.get(Client, donnees.client_id)

        if client is None:
            raise ValueError(
                f"Le client ID {donnees.client_id} n'existe pas."
            )

        lignes = [
            preparer_ligne_devis(db, ligne)
            for ligne in donnees.lignes
        ]

        devis = Devis(
            numero=generer_numero_devis(db),
            client_id=client.id,
            date_devis=date.today(),
            date_validite=donnees.date_validite,
            statut="BROUILLON",
            notes=donnees.notes,
            lignes=lignes,
        )

        db.add(devis)
        db.flush()

        # Total HT arrondi à deux décimales.
        total_ht = sum(
            (
                ligne.quantite * ligne.prix_unitaire
                for ligne in lignes
            ),
            Decimal("0.00"),
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        # Valide toute la transaction en une seule fois.
        db.commit()
        db.refresh(devis)

        return devis

    except Exception:
        db.rollback()
        raise

def lister_devis(db: Session) -> list[Devis]:
    """Retourne la liste des devis avec leurs lignes."""

    requete = (
        select(Devis)
        .options(selectinload(Devis.lignes))
        .order_by(Devis.id.desc())
    )

    return list(db.scalars(requete).all())

def obtenir_devis_par_id(
    db: Session,
    devis_id: int,
) -> Devis | None:
    """Récupère un devis par son identifiant, avec ses lignes."""

    requete = (
        select(Devis)
        .options(selectinload(Devis.lignes))
        .where(Devis.id == devis_id)
    )

    return db.scalar(requete)


def modifier_devis(
    db: Session,
    devis_id: int,
    donnees,
) -> Devis:
    """Modifie un devis existant uniquement s'il est en brouillon."""

    try:
        # 1. Rechercher le devis
        devis = obtenir_devis_par_id(db, devis_id)

        if devis is None:
            raise ValueError(
                f"Le devis ID {devis_id} n'existe pas."
            )

        # 2. Vérifier son statut
        if devis.statut != "BROUILLON":
            raise ValueError(
                "Seuls les devis en brouillon peuvent être modifiés."
            )

        # 3. Récupérer uniquement les champs envoyés
        modifications = donnees.model_dump(exclude_unset=True)

        # 4. Modifier les dates et les notes
        if "date_validite" in modifications:
            devis.date_validite = modifications["date_validite"]

        if "notes" in modifications:
            devis.notes = modifications["notes"]

        # 5. Remplacer les lignes si elles sont fournies
        if "lignes" in modifications:
            nouvelles_lignes = [
                preparer_ligne_devis(db, ligne)
                for ligne in donnees.lignes
            ]

            devis.lignes.clear()
            devis.lignes.extend(nouvelles_lignes)

        # 6. Enregistrer les modifications
        db.commit()
        db.refresh(devis)

        return devis

    except Exception:
        db.rollback()
        raise


def changer_statut_devis(
    db: Session,
    devis_id: int,
    nouveau_statut: str,
) -> Devis:
    """Change le statut d'un devis selon les transitions autorisées."""

    try:
        devis = obtenir_devis_par_id(db, devis_id)

        if devis is None:
            raise ValueError(
                f"Le devis ID {devis_id} n'existe pas."
            )

        transitions_autorisees = {
            "BROUILLON": ["ENVOYE"],
            "ENVOYE": ["ACCEPTE", "REFUSE"],
            "ACCEPTE": [],
            "REFUSE": [],
        }

        statuts_possibles = transitions_autorisees[devis.statut]

        if nouveau_statut not in statuts_possibles:
            raise ValueError(
                f"Impossible de passer du statut "
                f"{devis.statut} à {nouveau_statut}."
            )

        devis.statut = nouveau_statut

        db.commit()
        db.refresh(devis)

        return devis

    except Exception:
        db.rollback()
        raise
