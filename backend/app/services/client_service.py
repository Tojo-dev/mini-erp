from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.client import Client
from app.schemas.client import ClientCreate


def creer_client(db: Session, donnees: ClientCreate) -> Client:
    client = Client(**donnees.model_dump())

    db.add(client)
    db.commit()
    db.refresh(client)

    return client


def lister_clients(db: Session) -> list[Client]:
    requete = select(Client).order_by(Client.nom)
    return list(db.scalars(requete).all())
