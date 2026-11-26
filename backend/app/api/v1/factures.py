
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.v1.services import obtenir_db
from app.models.client import Client
from app.schemas.facture import FactureCreate, FactureRead
from app.schemas.paiement import PaiementCreate, PaiementRead
from app.services.facture_service import (
    creer_facture_acompte,
    emettre_facture,
    lister_factures,
    obtenir_facture_par_id,
)
from app.services.paiement_service import enregistrer_paiement
from app.services.pdf_service import generer_pdf_facture


router = APIRouter(
    prefix="/factures",
    tags=["Factures"],
)


@router.post(
    "",
    response_model=FactureRead,
    status_code=status.HTTP_201_CREATED,
)
def creer_une_facture(
    donnees: FactureCreate,
    db: Session = Depends(obtenir_db),
):
    try:
        return creer_facture_acompte(db, donnees)

    except ValueError as erreur:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(erreur),
        ) from erreur


@router.get(
    "/{facture_id}",
    response_model=FactureRead,
)
def obtenir_une_facture(
    facture_id: int,
    db: Session = Depends(obtenir_db),
):
    facture = obtenir_facture_par_id(db, facture_id)

    if facture is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"La facture avec l'identifiant {facture_id} "
                "est introuvable."
            ),
        )

    return facture


@router.post(
    "/{facture_id}/emettre",
    response_model=FactureRead,
)
def emettre_une_facture(
    facture_id: int,
    db: Session = Depends(obtenir_db),
):
    try:
        return emettre_facture(db, facture_id)

    except ValueError as erreur:
        message = str(erreur)

        code_http = (
            status.HTTP_404_NOT_FOUND
            if "n'existe pas" in message
            else status.HTTP_400_BAD_REQUEST
        )

        raise HTTPException(
            status_code=code_http,
            detail=message,
        ) from erreur

@router.get(
    "",
    response_model=list[FactureRead],
)
def obtenir_liste_factures(
    db: Session = Depends(obtenir_db),
):
    return lister_factures(db)


@router.post(
    "/{facture_id}/paiements",
    response_model=PaiementRead,
    status_code=status.HTTP_201_CREATED,
)
def enregistrer_un_paiement(
    facture_id: int,
    donnees: PaiementCreate,
    db: Session = Depends(obtenir_db),
):
    try:
        return enregistrer_paiement(db, facture_id, donnees)

    except ValueError as erreur:
        message = str(erreur)

        code_http = (
            status.HTTP_404_NOT_FOUND
            if "n'existe pas" in message
            else status.HTTP_400_BAD_REQUEST
        )

        raise HTTPException(
            status_code=code_http,
            detail=message,
        ) from erreur


@router.get("/{facture_id}/pdf")
def telecharger_pdf_facture(
    facture_id: int,
    db: Session = Depends(obtenir_db),
):
    facture = obtenir_facture_par_id(db, facture_id)

    if facture is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"La facture avec l'identifiant {facture_id} "
                "est introuvable."
            ),
        )

    client = db.get(Client, facture.client_id)

    if client is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Le client associé à cette facture n'existe pas.",
        )

    contenu_pdf = generer_pdf_facture(facture, client)

    return Response(
        content=contenu_pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="facture_{facture.numero}.pdf"'
            )
        },
    )
