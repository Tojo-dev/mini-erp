#from collections.abc import Generator

#from fastapi import APIRouter, Depends, status
#from sqlalchemy.orm import Session

#from app.db.session import SessionLocal
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.v1.services import obtenir_db


from app.schemas.client import ClientCreate, ClientRead
from app.services.client_service import creer_client, lister_clients


router = APIRouter(prefix="/clients", tags=["Clients"])


@router.post(
    "",
    response_model=ClientRead,
    status_code=status.HTTP_201_CREATED,
)
def creer(
    donnees: ClientCreate,
    db: Session = Depends(obtenir_db),
):
    return creer_client(db, donnees)


@router.get("", response_model=list[ClientRead])
def lister(db: Session = Depends(obtenir_db)):
    return lister_clients(db)
