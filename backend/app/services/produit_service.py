
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.models.produit import Produit
from app.schemas.produit import ProduitCreate


def generer_reference_produit(db: Session) -> str:
    """Génère une référence produit au format PROD-00001."""

    cle_verrou = 9_100_000_000

    db.execute(
        text("SELECT pg_advisory_xact_lock(:cle_verrou)"),
        {"cle_verrou": cle_verrou},
    )

    derniere_reference = db.scalar(
        select(func.max(Produit.reference)).where(
            Produit.reference.like("PROD-%")
        )
    )

    if derniere_reference is None:
        sequence = 1
    else:
        sequence = int(derniere_reference.rsplit("-", 1)[1]) + 1

    return f"PROD-{sequence:05d}"


def creer_produit(db: Session, donnees: ProduitCreate) -> Produit:
    try:
        produit = Produit(
            **donnees.model_dump(),
            reference=generer_reference_produit(db),
        )

        db.add(produit)
        db.commit()
        db.refresh(produit)

        return produit

    except Exception:
        db.rollback()
        raise


def lister_produits(db: Session) -> list[Produit]:
    requete = select(Produit).order_by(Produit.nom)
    return list(db.scalars(requete).all())
