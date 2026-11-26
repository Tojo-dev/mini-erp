from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.v1.services import obtenir_db
from app.schemas.produit import ProduitCreate, ProduitRead
from app.services.produit_service import creer_produit, lister_produits


router = APIRouter(prefix="/produits", tags=["Produits"])


@router.post(
    "",
    response_model=ProduitRead,
    status_code=status.HTTP_201_CREATED,
)
def creer(
    donnees: ProduitCreate,
    db: Session = Depends(obtenir_db),
):
    try:
        return creer_produit(db, donnees)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cette référence produit existe déjà.",
        )


@router.get("", response_model=list[ProduitRead])
def lister(db: Session = Depends(obtenir_db)):
    return lister_produits(db)
