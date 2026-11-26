
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, selectinload

from app.models.service import Service
from app.schemas.service import ServiceCreate
from app.models.devis import Devis


def generer_reference_service(db: Session) -> str:
    """Génère une référence au format SRV-00001."""

    cle_verrou = 9_200_000_000

    db.execute(
        text("SELECT pg_advisory_xact_lock(:cle_verrou)"),
        {"cle_verrou": cle_verrou},
    )

    derniere_reference = db.scalar(
        select(func.max(Service.reference)).where(
            Service.reference.like("SRV-%")
        )
    )

    if derniere_reference is None:
        sequence = 1
    else:
        sequence = int(derniere_reference.rsplit("-", 1)[1]) + 1

    return f"SRV-{sequence:05d}"


def creer_service(db: Session, donnees: ServiceCreate) -> Service:
    try:
        service = Service(
            **donnees.model_dump(),
            reference=generer_reference_service(db),
        )

        db.add(service)
        db.commit()
        db.refresh(service)

        return service

    except Exception:
        db.rollback()
        raise

def lister_services(db: Session) -> list[Service]:
    requete = select(Service).order_by(Service.nom)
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
