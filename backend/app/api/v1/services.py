from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.schemas.service import ServiceCreate, ServiceRead
from app.services.service_service import creer_service, lister_services

router = APIRouter(prefix="/services", tags=["Services"])


def obtenir_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post(
    "",
    response_model=ServiceRead,
    status_code=status.HTTP_201_CREATED,
)
def creer(
    donnees: ServiceCreate,
    db: Session = Depends(obtenir_db),
):
    try:
        return creer_service(db, donnees)
    except ValueError as erreur:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(erreur),
        ) from erreur


@router.get("", response_model=list[ServiceRead])
def lister(db: Session = Depends(obtenir_db)):
    return lister_services(db)
