
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.models.client import Client
from app.services.pdf_service import generer_pdf_devis

from app.api.v1.services import obtenir_db
from app.schemas.devis import (
    DevisCreate,
    DevisRead,
    DevisUpdate,
    DevisStatutUpdate,
)
from app.services.devis_service import (
    creer_devis,
    lister_devis,
    obtenir_devis_par_id,
    modifier_devis,
    changer_statut_devis,
)

router = APIRouter(
    prefix="/devis",
    tags=["Devis"],
)


# POST : créer un devis
@router.post(
    "",
    response_model=DevisRead,
    status_code=status.HTTP_201_CREATED,
)
def creer_un_devis(
    donnees: DevisCreate,
    db: Session = Depends(obtenir_db),
):
    try:
        return creer_devis(db, donnees)

    except ValueError as erreur:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(erreur),
        ) from erreur


# GET : lister tous les devis
@router.get(
    "",
    response_model=list[DevisRead],
)
def obtenir_liste_devis(
    db: Session = Depends(obtenir_db),
):
    return lister_devis(db)

@router.get(
    "/{devis_id}",
    response_model=DevisRead,
)
def obtenir_un_devis(
    devis_id: int,
    db: Session = Depends(obtenir_db),
):
    devis = obtenir_devis_par_id(db, devis_id)

    if devis is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Le devis avec l'identifiant {devis_id} est introuvable.",
        )

    return devis


@router.put("/{devis_id}", response_model=DevisRead)
def modifier_un_devis(
    devis_id: int,
    donnees: DevisUpdate,
    db: Session = Depends(obtenir_db),
):
    try:
        return modifier_devis(db, devis_id, donnees)

    except ValueError as erreur:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(erreur),
        ) from erreur


@router.patch("/{devis_id}/statut", response_model=DevisRead)
def changer_statut_un_devis(
    devis_id: int,
    donnees: DevisStatutUpdate,
    db: Session = Depends(obtenir_db),
):
    try:
        return changer_statut_devis(
            db,
            devis_id,
            donnees.statut,
        )

    except ValueError as erreur:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(erreur),
        ) from erreur


@router.get("/{devis_id}/pdf")
def telecharger_pdf_devis(
    devis_id: int,
    db: Session = Depends(obtenir_db),
):
    devis = obtenir_devis_par_id(db, devis_id)

    if devis is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Le devis ID {devis_id} n'existe pas.",
        )

    client = db.get(Client, devis.client_id)

    if client is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Le client associé à ce devis n'existe pas.",
        )

    contenu_pdf = generer_pdf_devis(devis, client)

    return Response(
        content=contenu_pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="devis_{devis.numero}.pdf"'
            )
        },
    )
